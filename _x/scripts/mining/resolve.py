"""把原文链接解析成真实 PDF（OA 落地页 → PDF 回落）。

下载失败的主因：OpenAlex 的 oa_url 指向出版社 HTML。解析顺序（先免费后付费，全失败才判 failed）：
  1 直链本身就是 PDF
  2 HTML 里的 <meta name="citation_pdf_url"> / <link type="application/pdf">
  3 页面里第一个像 PDF 的链接（同域优先）
  4 Unpaywall（按 DOI）
  5 Semantic Scholar（按 DOI）
  6 arXiv（按 arXiv id）

作为库调用：
    from mining.resolve import resolve_pdf
    url, how = resolve_pdf(landing_url, doi="10.xxxx/yyy")
"""
from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 FactorMiner/1.0"
EMAIL = "factor-miner@example.com"
TIMEOUT = 40


def _get(url: str, timeout: int = TIMEOUT) -> tuple[bytes, str]:
    req = urllib.request.Request(
        url, headers={"User-Agent": UA, "Accept": "application/pdf,text/html;q=0.8,*/*;q=0.5"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(), (r.headers.get("Content-Type") or "")


def _is_pdf(data: bytes) -> bool:
    return data[:4] == b"%PDF"


def _from_html(html: str, base: str) -> list[str]:
    urls: list[str] = []
    for pat in (r'<meta[^>]+name=["\']citation_pdf_url["\'][^>]+content=["\']([^"\']+)',
                r'<link[^>]+type=["\']application/pdf["\'][^>]+href=["\']([^"\']+)'):
        urls += re.findall(pat, html, re.I)
    urls += re.findall(r'href=["\']([^"\']+\.pdf[^"\']*)["\']', html, re.I)
    return [urllib.parse.urljoin(base, u) for u in urls[:4]]


def _unpaywall(doi: str) -> str:
    try:
        data, _ = _get(f"https://api.unpaywall.org/v2/{urllib.parse.quote(doi)}?email={EMAIL}")
        best = json.loads(data).get("best_oa_location") or {}
        return best.get("url_for_pdf") or best.get("url") or ""
    except Exception:
        return ""


def _semantic(doi: str) -> str:
    try:
        data, _ = _get("https://api.semanticscholar.org/graph/v1/paper/DOI:"
                       + urllib.parse.quote(doi) + "?fields=openAccessPdf")
        return (json.loads(data).get("openAccessPdf") or {}).get("url") or ""
    except Exception:
        return ""


def _arxiv(url: str) -> str:
    m = re.search(r"arxiv\.org/(?:abs|pdf)/([0-9.]+)", url or "")
    return f"https://arxiv.org/pdf/{m.group(1)}" if m else ""


def resolve_pdf(url: str, doi: str = "") -> tuple[str, str]:
    """返回 (可用 PDF 地址, 解析方式)；全部失败返回 ("", 原因)。"""
    if not url:
        return "", "无地址"
    for cand in [url] + ([_arxiv(url)] if _arxiv(url) else []):
        try:
            data, ctype = _get(cand)
        except Exception as e:  # noqa: BLE001
            continue
        if _is_pdf(data):
            return cand, "直链 PDF"
        if "html" in ctype.lower() or data[:5].lower().startswith(b"<!doc"):
            for link in _from_html(data.decode("utf-8", "ignore"), cand):
                try:
                    d2, _ = _get(link)
                except Exception:
                    continue
                if _is_pdf(d2):
                    return link, "页面内 PDF 链接"
    if doi:
        for fn, how in ((_unpaywall, "Unpaywall"), (_semantic, "Semantic Scholar")):
            cand = fn(doi)
            if not cand:
                continue
            try:
                data, _ = _get(cand)
            except Exception:
                continue
            if _is_pdf(data):
                return cand, how
    return "", "全部解析失败"
