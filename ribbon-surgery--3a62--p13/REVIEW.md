# 评审入口

V1 冻结版本为 `454516ca`。[原始独立评审](../_lab/batches/20261202-3a62e0c216f4/reviews/systems/P13.md) 由批次评审人维护；项目作者的逐点改动、命令与结果见 [迭代记录](ITERATIONS.md)。V3 已通过独立复查。

复查者可运行 `python -B -m unittest -v`，再运行 `python -B ribbon.py verify evidence/itinerary.json --source examples/disjoint.json --plan examples/itinerary.json`。将计划替换为 examples/stale-plan.json 会返回退出码 2。

[发布版本的独立验收与复验命令](ACCEPTANCE.md)
