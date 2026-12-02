# P07 V3 独立终验 · 通过

2026-12-02 02:16 UTC，/root/exchange_finish，独立复验。git archive c16aa898a3554ab4c99e877b7297912625253283 decade-strip--f032a235--p07 解到 /tmp/xrfinal/07；Linux 6.18.64、Python 3.12.14。

- 旧工作包回归。将初审曾获成功的错误来源包原样传给 verify，现以退出码 2 指明 TP2058e 1933、CSV row 2、source_line expected 1, found '7777'。另对 CA667 的第二个年度分别单独扰动三列，每次 verify 都退出 2，准确报告字段及其原值 4、19、630。对初审的 FOREST1- / 980 输入依次执行 unpack、pack、verify，保留档号、年份、1.20 mm 和原始 tick 120。对 FOREST1- / 1980 连续五字节歧义，默认退出 2 并提示选择；--year-layout four 成功解包。
- V3 实际操作。python decade_strip.py unpack samples/CA667-SS004B.rwl /tmp/xrfinal/b7 --header-lines 3 --year-layout bce，得到 196 条年度行。在生成的 CSV 与原始 RWL 间，用报告行列截取 I6，另用原数据行第 8–12 列起年和六列偏移重算年份，逐条检查来源记号、年份及 Decimal 毫米数，196/196 一致。把 −2649 年从 0.680 改至 0.681 mm，pack、verify 新输出均为 196 annual rows verified；打开新 RWL，其第 4 行第 13 列字段是 681。对旧 RWL 核验返回 2，指出 −2649 年 681/680。
- 自行执行 python docs/bce_check.py，完整重新导入归档后确认范围 −2649…−2454、首末 .68/.82 mm；python -m unittest discover -s tests -q 为 9 项通过。样本覆盖 SS004B 一支芯以及 HF407 的 164 个现代年份键，没有把单支芯结果外推到全站古年份方言。
