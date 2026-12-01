# 实验阶段

| 阶段 | 工作与验证 | 结果及剩余问题 |
| --- | --- | --- |
| V0 · 实质试验 | 在 1 V 激励下直接手解失衡桥的两个内节点，归一到 1 A，运行 `python bridge_probe.py`。 | 电位 7/13、8/13 V，供电 11/13 A；归一化横臂为 −1/11 A，耗散为 13/11 W。原始记录 evidence/v0.txt。待考察任意拓扑的处理。 |
| V1 · 实质实现 | 从固定桥推广到有理数接地节点解、Dijkstra、逐条删除、浮置/断开语义和 JSON/CSV CLI。Python 3.12.14 上执行 README 三个入口和 7 项 unittest；实验命令 `python weave.py study --out evidence/study`。 | 全 20 格符合手算；平衡与失衡桥横臂删除分别产生 0、1/55 Ω 增量。26 个连通情境的守恒和功率残差严格为零。27 个情境共 253 次删除。evidence/v1-tests.txt 与 evidence/v1.sha256 固定代码、输入和测试版本。待独立检视问题、方法及反例，继而推进 V2、V3。 |

已审查版本由评审记录填写。V1 检查清单文件的 SHA-256 为 `8842c566fd9f599e9909346a2ddb2538fe38141dd1cc6b3477244f93d62127c0`。用 `sha256sum -c evidence/v1.sha256` 核对。开发者没有签署独立审查结论。
