# P03 该留几张座 · 最终复现评审 C

**通过。** V3 所给有限需求情景下的确定性及随机化保护策略、各世界后悔值、名义基线和并列决策均可复验。上一轮的重复输入反例已获明确诊断。

工单为 20261202-cfd2505b6a-P03。评审者为 /root/research_repro。2026-12-03 从冻结提交 `3fb461ed76acdac0e75baaeab48789a8ce2e1f49` 独立导出项目，采用 Linux x86_64、Python 3.12.14、SciPy 1.17.0 与 Matplotlib 3.10.8。

```sh
python reviews/repro_c_checks.py
python experiment.py --out reproduced
python robust_study.py --lp --out reproduced/robust_grid.csv
python robust.py cases/uncertain.json --json
python figure.py --data reproduced --out reproduced/decisions.png
```

独立旧实验复算覆盖 378+441 行。重复的需求键 “8” 在 CLI 入口退出 2，合并权重的合法对照收入为 80。新版形状、信号、曲线、汇总、42 行最坏后悔数据及原研究图均按字节重现。42 组中有 24 组随机化严格改善，逐组与可任意混合全部席数的线性规划对照，最大差 8.8818×10⁻¹⁶。默认情景组的纯策略 4、5 席均有最坏后悔 4；按 4/5 概率取 5 席的混合政策得到 16/5。

## 独立三世界手算

把下面的对象保存为 three.json，运行 `python robust.py three.json --json`。

```json
{"capacity":7,"low":"13/4","high":10,"worlds":[
  {"name":"quiet","demand":{"0":1},"nominal_weight":1},
  {"name":"busy","demand":{"7":1},"nominal_weight":999},
  {"name":"middle","demand":{"3":1},"nominal_weight":1}]}
```

设随机保护数的均值为 x。无人世界后悔为 (13/4)x；七人世界为 (27/4)(7−x)。两个条件相等给出 x=189/40。这构成任何政策的最坏后悔下界 2457/160。选 4、5 席且高位概率 29/40 时，中间世界后悔只有 897/160，故下界可达。程序精确给出这些分数、两个起约束作用的世界和纯策略 5 席的 65/4。

交换 quiet、busy 的名义权重后，名义策略从 7 席改成 0 席，最坏后悔与最优抽签不变。另测容量为零，程序仅给定 0 席且损失为零；容量 2、两档票价均 10、确定有 4 人时，所有整数保护量 0、1、2 都列为最优。此处的结论依赖预先列出的世界与一次决策前的独立抽签。
