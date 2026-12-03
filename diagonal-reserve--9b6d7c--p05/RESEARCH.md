# 方法依据与 V0 试算

**复核承诺。** 估值日、尾因子、训练配对、次年实际值都能从 CSV 或命令重建。逐事故年的最终值减末次已知累计额，汇总在同一计量单位下。对实付三角，该差是估计未付金额；对已发生赔款三角，该差是从最新已发生金额至最终值的预计发展。

**需求证据。** R ChainLadder 指南的 RAA 案例将年末最新一条对角线当作已知赔款，逐事故年列出最新额、最终额、差额，并演示另一尾部假设如何改变结果。复核者需要对齐估值日期与尾部假设才能复现公开表。本工具让复核者用两次离线命令分别重开公开表和提前一年的预测，查看逐格依据、覆盖率和误差。[ChainLadder 指南，RAA 与 MackChainLadder 小节](https://mages.github.io/ChainLadder/articles/ChainLadder.html)

|实际参照|核对位置与采用的取舍|
|---|---|
|Taylor 与 McGuire，CAS Monograph 3|§1.4，式 (1-8) 的上下两列使用相同事故年，式 (1-9)、(1-11) 分别为从最新对角线滚推、最终累计减最新累计。实现输出双列之和及全部贡献行；显式尾因子作用在最后一列之后。[PDF](https://www.casact.org/sites/default/files/2021-02/03-Taylor.pdf)|
|R ChainLadder，RAA 样例|核对 1982 年的 15599→15496 冲回、1988 年前三期数据及 1990 截面 Latest / Ultimate / IBNR 的公开标杆 160987.00 / 213122.23 / 52135.23。本工具只估计确定性点值。[结果与三角表](https://mages.github.io/ChainLadder/articles/ChainLadder.html)|
|Python Chainladder，Development|源码说明 volume 为默认方法，drop_valuation 以配对起始时点命名，有零分母的单项比率可被排除。这里直接把截至估值年的原始观察值交给拟合器，按成对两列的合计相除；零起点的配对继续列在底稿，若总起点为零则专门标记。两者在存在零起点的样本上可能不同。[源码](https://github.com/casact/chainladder-python/blob/master/chainladder/development/development.py)|
|RAA 数据|原始资料为 RAA《Historical Loss Development》(1991) 第 96 页，普通责任险自动临分业务。保留 Python 项目的 55 条长表数据，以日历年减事故年加一生成示例 CSV。用 R 指南的宽表核对数值。金额沿用源数据单位。[数据说明](https://github.com/mages/ChainLadder/blob/master/man/RAA.Rd) · [长表](https://github.com/casact/chainladder-python/blob/master/chainladder/utils/data/raa.csv)|

**主要不确定性。** 提前一年评估会使最后一个发展因子失去唯一的配对；底稿必须保留因此无法打分的事故年，同时允许其余格子的下一年回测。验收以 1990 的三项标杆、1989 的封存对角线，以及篡改留出信息后的拟合不变性为准。

**独立 V0。** 从长表用 SQLite 自连接配对，将两列金额分别求和。以 Python 浮点乘积独立复核核心假设。读入 55 格得到最终额 213122.22826121017。1989 截面的 9 个老事故年里可预测 8 个；第 9→10 期缺配对。向全部 1990 实际额加 123456 后，1989 的因子逐项相等。独立结果保存在 evidence/v0-result.json。运行 `python research/v0.py`。

**V3 对照。** R 指南提供各事故年结果，CAS 式 (1-8) 约束每个截面的同源配对，Python Development 的 drop_valuation 定义展示了截断日期错一格的风险。连续试算现将三项约束合在一套导出表中。同一条 1982–1990 实绩的日历对角线只在先前估值年的误差表出现一次；下一评估年可进入新训练。测试改变 2022 实绩后，只在 2022 及以后拟合中吸收。公开 RAA 回测保留 81 个因子记录的配对数与原始列和。可和 V0 从长表的独立结果逐项比对。[完整试算](evidence/raa-rolling/vintages.csv)
