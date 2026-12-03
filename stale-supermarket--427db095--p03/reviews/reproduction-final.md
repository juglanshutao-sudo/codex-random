# 独立复现终审

评审人 /root/repro。被审提交 `546ea65b9a29e7b7c169a2b7c59c10233575c081`。逐文件从该提交的 Git blob 提取到独立临时目录，执行下列项目入口。

**首审项已关闭。** 运行 `python -B reviews/reproduction_check.py`。时间 100000000000.000001、100000000000.000002 按原值分别导出；含亚微刻尾数的 1.00000000000000000000000000001 返回 2，错误包含输入第 2 行。三台七单逐刻扣减队首的独立模型仍与三种策略逐行吻合。

**无刷新与交互通过。** 完整执行 `python -B lab.py study --out out/study`、`python -B compare.py out/study --out out/analysis`、`python -B lab.py study --batches 1 --periods 400 --out out/no-refresh`。对应三个目录的所有输出均与随附证据逐字节一致。用 `python -B lab.py replay examples/burst.csv --servers 12 --period 400 --out out/frozen` 另核对 48 单，实际所见均 (0,0)，所选台逐行等于 (a,b)[tie]；与第一候选随机基线的去向可不同。

从 replicates.csv 按种子取两种批量的旧快照及即时流四个均值，用十进制独立重算差中差后取 16 个种子均值。T=.5、8、32 分别得 +0.09887025127795、+0.00685402618734、−0.03296567814258。单件无刷新组另重算旧减随机均值 +0.14375235733246。对照结果包含零的配对区间，不能从这批均值断定两个策略有固定方向的等待差。13 项单元测试通过。结论针对给定窗口、周期和负载。未发现阻塞项。
