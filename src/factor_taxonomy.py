"""因子分类：8 大类 / 约 35 子类，按「构造语义优先、名称关键词兜底」判定。

原则：大类只保留 8 个（页面筛选不会因为类太多而失效），子类控制在 35 上下（细但不成碎片）。
另外给出中低频判定：中低频 = 日频数据、日/周/月/季调仓；需要分钟/逐笔/盘口数据者为高频。
"""
from __future__ import annotations
import re

# ---------- 中低频判定 ----------
HF_STRONG = re.compile(r"分钟|秒级|逐笔|tick|盘口|订单簿|订单流失衡|委托队列|level[- ]?2|超高频|高频|intraday|尾盘|开盘 ?30|收盘 ?30", re.I)
HF_DATA = re.compile(r"分钟线|分钟数据|逐笔成交|level2|Level-2|盘口数据|tick数据", re.I)

def freq_class(name: str, formula: str, data_source: str, extra: str = "") -> tuple[str, str]:
    """返回 (中低频 | 高频 | 待确认, 依据)。"""
    blob = " ".join(x or "" for x in (name, formula))
    if HF_STRONG.search(blob):
        return "高频", "名称或构造含分钟/逐笔/盘口口径"
    if HF_DATA.search(data_source or ""):
        return "高频", "数据源为分钟/逐笔/Level2"
    if re.search(r"shareholder|holders|股东户数|分红|业绩预告|公告|财报|季报|年报", blob + (extra or "")):
        return "中低频", "财报/事件/季频口径"
    return "中低频", "日频行情或财务字段，日/周/月调仓"

# ---------- 分类规则 ----------
# (大类, 子类, 正则)；自上而下取第一个命中
RULES: list[tuple[str, str, str]] = [
    # 机器学习 / 合成
    ("机器学习", "深度学习预测", r"神经网络|神经网络|CNN|LSTM|GRU|transformer|attention|深度学习|GAN|VAE|AutoEncoder"),
    ("机器学习", "树模型与集成", r"XGBoost|LightGBM|随机森林|CatBoost|GBDT|Stacking|集成学习"),
    ("机器学习", "符号回归与自动挖掘", r"遗传规划|符号回归|自动因子|auto.?alpha|AlphaNet|神经网络因子挖掘"),
    ("机器学习", "因子合成", r"合成因子|复合因子|因子合成|等权合成|IC加权|打分模型|多因子打分"),
    # 预期与分析师
    ("预期与分析师", "一致预期水平", r"一致预期|consensus|EPS一致|预测EPS|盈利预测"),
    ("预期与分析师", "预期修正", r"修正|上调|下调|revision|目标价调整|评级调整|盈利上调"),
    ("预期与分析师", "分析师覆盖与分歧", r"覆盖度|覆盖数量|分析师数量|分歧|离散度|dispersion"),
    ("预期与分析师", "盈余惊喜", r"SUE|盈余惊喜|超预期|业绩超预期|earnings surprise|PEAD|漂移"),
    # 事件驱动
    ("事件驱动", "业绩与公告事件", r"业绩公告|业绩预告|公告后|财报发布|盈余公告"),
    ("事件驱动", "股东与治理事件", r"股权激励|回购|增持|减持|质押|定增|并购|重组|股权转让|员工持股"),
    ("事件驱动", "指数与成分调整", r"指数调整|成分股调整|纳入|剔除|调样"),
    # 机构与持仓
    ("机构与持仓", "公募与机构持仓", r"公募|基金持仓|机构持仓|持仓比例|重仓|基金持股"),
    ("机构与持仓", "北向与外资", r"北向|沪股通|深股通|外资|陆股通|QFII"),
    ("机构与持仓", "股东行为", r"股东户数|股东人数|股东结构|户均持股|十大股东"),
    ("机构与持仓", "资金流向", r"资金流|净流入|主力流入|大单净|主动买入|资金流向|moneyflow"),
    # 超买超卖（技术震荡指标，需在情绪类之前判定）
    ("量价", "超买超卖", r"RSI|KDJ|CCI|\bWR\b|威廉|超买|超卖|乖离|BIAS|PSY|心理线"),
    # 情绪与文本
    ("情绪与文本", "舆情与文本", r"文本|舆情|新闻|研报文本|语义|情感|BERT|LLM|语料|公告文本"),
    ("情绪与文本", "情绪与关注度", r"情绪|关注度|搜索指数|热度|百度指数|雪球|股吧|sentiment"),
    ("情绪与文本", "交易行为偏差", r"彩票|博彩|处置效应|过度自信|羊群|MAXRET|最大单日|极端收益|异质信念"),
    # 风险与风格
    ("风险与风格", "规模", r"市值|规模|size|log\(?close.*share|流通市值|总市值"),
    ("风险与风格", "Beta 与系统性风险", r"beta|β|市场敏感度|系统性风险|下行beta|corr.*index"),
    ("风险与风格", "波动与特质风险", r"波动率|volatility|std|标准差|特质|idio|残差波动|振幅|amplitude"),
    ("风险与风格", "流动性", r"amihud|非流动|流动性|换手|turn|成交额|amount|容量|冲击成本"),
    ("风险与风格", "尾部与偏度", r"偏度|峰度|skew|kurt|尾部|VaR|最大回撤|下行风险"),
    # 基本面
    ("基本面", "价值", r"账面市值比|BP|EP|SP|CFP|市盈率|市净率|市销率|股息率|dividend yield|估值"),
    ("基本面", "成长", r"营收同比|营业收入.*增长|净利润.*增长|同比增长|yoy|增速|growth"),
    ("基本面", "盈利质量", r"ROE|ROA|毛利率|净利率|盈利|profit|margin|现金流|CFO|应计|accrual|非经常"),
    ("基本面", "杠杆与偿债", r"资产负债率|负债|杠杆|流动比率|速动比率|debt|leverage|利息保障"),
    ("基本面", "营运效率", r"周转|turnover ratio|存货|应收账款|营运|assetsturn"),
    ("基本面", "分红与回报", r"分红|股息|派息|回购收益率|红利|payout"),
    # 量价（技术）
    ("量价", "反转", r"反转|reversal|rev\b|短期反转|隔夜收益|intraday_rev|REV_"),
    ("量价", "动量", r"动量|momentum|mom|趋势延续|12-1|6-1"),
    ("量价", "价量关系", r"correlation.*volume|correlation.*vol|covariance|价量|量价相关|price.?volume|显著性|salience"),
    ("量价", "量能与成交结构", r"volume|vol\b|成交量|成交额|量比|量能|vwap|amount"),
    ("量价", "形态与通道", r"K线|影线|实体|上影|下影|通道|channel|区间位置|形态"),
    ("量价", "均线与趋势", r"EMA|MA\d|均线|moving average|trend|趋势|通道突破|新高|新低"),

    ("量价", "波动特征", r"stddev|std\(|波动|volatility|振幅|range"),
    ("量价", "流动性特征", r"turn|换手|amihud|illiquidity|成交额"),
    ("量价", "关联与网络结构", r"PC1|主成分|中心性|Katz|最小生成树|网络|关联|principal component|co-?movement|共振"),
    ("量价", "供求与融资", r"股票发行|净增发|增发|NSI|融资余额|融券|回购规模"),
    ("机器学习", "时序预测", r"时序模型|Kronos|时序大模型|时间序列预测"),
    ("机器学习", "收益预测", r"收益预测|预测因子|ML 收益|机器学习收益"),
    ("基本面", "盈利质量", r"毛利|平均总资产|营业成本|净利润|经营性现金流"),
    ("量价", "排序与分位", r"^rank\(|zscore\(|排序|分位"),
    ("量价", "滞后与滚动统计", r"ts_rank|ts_zscore|quantile|decay_linear|delay\(|ref\(|ts_mean|ts_std|ts_sum|ts_min|ts_max"),
    ("量价", "价格水平回溯", r"收盘价|开盘价|最高价|最低价|close|open|high|low"),
]

FALLBACK = ("量价", "其他量价")

def classify(name: str, formula: str, old_cat: str = "", old_sub: str = "") -> tuple[str, str]:
    blob = " ".join(x or "" for x in (name, formula, old_sub))
    for cat, sub, pat in RULES:
        if re.search(pat, blob, re.I):
            return cat, sub
    # 名称里带“基本面/财务/因子收益率”等再兜一层
    if re.search(r"财务|资产负债|营收|利润|现金流", blob):
        return "基本面", "盈利质量"
    return FALLBACK

# ---------- 因子变化周期（cycle / cycle_bucket） ----------
# 只用关键词判定，规则从「最具体」到「最笼统」，命中即停；判不出来就留「未标注」。
EVENT = re.compile(r"公告|预告|快报|PEAD|盈余公告|漂移|停复牌|复牌|解禁|并购|重组|股权转让|举牌|回购|减持|增持|质押|激励|指数调整|成分调整|纳入|剔除|新股|上市首日")
SLOW_Y = re.compile(r"年度|每年|近\s*3\s*年|连续\s*\d+\s*年|分红年数|上市年限|成立年份|多年")
SEASON = re.compile(r"营业收入|营收|净利润|归母|净资产|总资产|资产总额|总负债|负债|资产负债|现金流|经营活动现金|应计|毛利|ROE|ROA|EPS|BPS|每股|股息|分红|派息|财报|季报|年报|财务|股东户数|基金持仓|机构持仓|持仓比例|股权|质押比例|账面|权益|销售|盈利能力|成长|同比|环比|单季")
ANALYST = re.compile(r"分析师|一致预期|预测|目标价|评级|覆盖|上调|下调|修正|SUE|盈余惊喜|超预期|乐观|悲观|预期净利润|预期营收|分歧|离散")
FAST = re.compile(r"close|high|low|open|volume|amount|turnover|vwap|return|换手|成交|波动|振幅|动量|反转|均线|MA\d|K线|影线|收盘|开盘|最高|最低|涨停|跌停|量比|非流动|AMIHUD|BETA|tick|分钟|盘口|收益|涨跌|换手率", re.I)
CAT_DEFAULT = {
    "技术/量价": ("日频", "量价字段日频更新；周/月调仓"),
    "量价": ("日频", "量价字段日频更新；周/月调仓"),
    "机器学习": ("日频", "多数量价输入，日频更新；周/月调仓"),
    "预期与分析师": ("月频", "分析师预期按月更新；月调仓"),
    "文本/另类": ("月频", "文本/舆情按月更新；月调仓"),
    "财务与基本面": ("季频", "财报季度更新；季度调仓"),
    "机构与持仓": ("季频", "持仓/股东数据季度披露；季度调仓"),
    "事件驱动": ("事件驱动", "按公告事件触发"),
}


MONTH = re.compile(r"月度|按月|月均")


def cycle_of(name: str, formula: str, data_source: str, category: str = "") -> tuple[str, str]:
    """返回 (cycle, frequency_raw)。cycle 取值：快变（日频）/中变（月频）/慢变（季频）/慢变（年度）/事件驱动/未标注。"""
    blob = " ".join(x or "" for x in (name, formula))
    allx = blob + " " + (data_source or "")
    if EVENT.search(blob):
        return "事件驱动", "公告/事件驱动；事件发生时更新"
    if SLOW_Y.search(blob):
        return "年度", "年度口径；年频更新"
    if MONTH.search(allx):
        return "月频", "月度口径/月频调仓"
    if ANALYST.search(blob):
        return "月频", "分析师预期按月更新；月调仓"
    if SEASON.search(allx):
        return "季频", "财报/披露字段季度更新；季度调仓"
    if FAST.search(allx):
        return "日频", "量价字段日频更新；周/月调仓"
    cat = (category or "").split("/")[0].strip()
    return CAT_DEFAULT.get(cat, ("月频", "按所属大类推定；月调仓"))
