# P04 预注册实验协议（登记回读前，仅研究设计）
目标是定量检验恒物性单程逆流换热器 ε–NTU 公式在近等热容率处的 binary64 误差。对象是直接翻译公开分式与代数恒等改写。结果只对给定浮点实现和网格下结论。
H1: NTU ∈ {0.1,0.3,1,3,10}，Cr=1-2^-k，整数 k=4..52，至少一个点的直接分式绝对误差 >1e-4；H2: 同一 245 点上完整 expm1 改写最大绝对误差 <1e-14。任何门槛失败均应单独报告。
诊断组不纳入上述主终点。取精确相等、紧邻 1 的可表示数、Cr=0 和 NTU=0，分析局部单调性、物理范围、出口温度和双侧热量。固定阈值 1e-6 用平衡极限，其余区域用稳定算法，单独隔离提前换极限的误差。附仅修复分子基线。用 Decimal.from_float 参照每个实参，工作精度至少 80 位。CSV逐点记录，分母与排除点须可追。
研究对象与旧 pinch-mean 不同。旧项目分析给定端温差的 AM/LMTD 偏差；本实验考察无量纲有效度分子和分母的浮点消减。独立资料预读日期 2026-12-02。
- EnergyPlus 8.8 Engineering Reference, Plant Loop Fluid-to-Fluid Heat Exchanger：研究模型的物理定义与逆流分式。 https://bigladdersoftware.com/epx/docs/8-8/engineering-reference/heat-exchangers.html#plant-loop-fluid-to-fluid-heat-exchanger
- ht 1.2.0 文档及 hx.py 对应发布版源码：直接分式与平衡分支；代理查看了源码。 https://ht.readthedocs.io/en/latest/_modules/ht/hx.html#effectiveness_from_NTU
- Python 数学库 math.expm1 和 Decimal.from_float 文档：小自变量指数差与二进制输入精确转换。 https://docs.python.org/3/library/math.html#math.expm1 和 https://docs.python.org/3/library/decimal.html#decimal.Decimal.from_float
