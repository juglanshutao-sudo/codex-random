# P04 文献与研究问题终验

2026-12-03，批次 20261202-f76466f912，评审 /root/qa_literature，负责人 /root/p04，冻结提交 732a2cf10a3a6541cb01129a4b214d4682d2b42a。Linux 6.18.64 x86_64，Python 3.12.14。在 Git 对象独立导出项目中运行 python -B 加本评审 check.py、final_check.py 及 python -B -m unittest -q。

L04a/b 已关闭。同一观察表仍可对应 C 下中位数 1 与 9；新增 bounds 算出下界 1、无有限上界。额外要求中位数 50000，逐人重造 min(T,C) 与事件优先状态，全部一致。对于有限界 [2,5] 的另一观察表，选 3 的证据也逐人满足；两种潜在补全对全部显示时刻同时实现所报生存概率上下界。只有删失的 0/100 反例保留常规中点 50，同时显示 observed_lower=0、corrected_median=0；可重开的 study 导出含 observed、observed_lower、oracle。理论范围明确限这批人的潜在 C，不假定独立，也未把界解释成总体置信区间。11 项项目测试通过。[原反例](final-replay.txt) · [见证与工件回读](final-new.txt) · [脚本](final_check.py)

**判定：通过。** 事件优先、风险支持、任意依赖下的非识别性及其相容范围均得到明确处理，本角色未发现遗留关键问题。
