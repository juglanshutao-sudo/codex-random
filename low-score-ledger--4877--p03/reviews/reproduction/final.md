# P03 终审 · 独立复现通过

2026-12-03，/root/research_repro。Linux x86_64，Python 3.12.14。从 b0726defab1c04ebee88a45225553006b4fbb881 用 git archive 导出项目，并在临时目录重跑 120 个重复和单元测试。run --out 生成的原始计数、前缀、逐重复表和汇总与归档逐字节一致；boundary 的 12 行及 transfer 的发布表也与重跑逐字节一致。[命令和原始结果](final-run.txt)

从固定拟合参数直接累加 8 档赛程的四个联合概率乘以其对数增益，独立核对新 CLI。在 80 场和 2,400 场训练量，未来参数取 −0.16、−0.04、+0.12。六组的平均期望、t 区间端点与 CLI 差均小于 10⁻¹⁴，正增益历史数逐组一致。以 80 场、未来 −0.04 为例，4/40 条历史有正增益，平均为 −0.0142266 nats/场。[独立程序](final-probe.py) · [逐组数值](final-probe.txt)

边界重拟合获得 ε=10⁻¹⁴、10⁻¹⁰、10⁻⁶ 的短历史结果 −0.00067196、+0.00005492、+0.00078175，独立重算一致；较长三组保持同值。原短前缀数字依赖数值边界的解释问题已关闭。结论限定于给定真实边际、固定生成器与训练历史，区间描述模拟均值的不确定性。重跑独立程序前依次执行 `python3 ledger.py run --out results` 和 `python3 ledger.py boundary > boundary.csv`，随后在项目根运行 `python3 reviews/reproduction/final-probe.py`。
