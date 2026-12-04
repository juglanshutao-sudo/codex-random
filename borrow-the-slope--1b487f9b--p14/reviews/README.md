# 借坡学车 · 独立审查记录

## R1 等目标交互预算的迁移训练

工单 FDEEP-1B487F9B-P14-R1。本轮三名评审分别在独立目录核对同一份[冻结源码与输出](https://github.com/juglanshutao-sudo/codex-random/commit/a83b16839705381824f63180abcaea999c8e9672)。既有研究、方法和复现三项职责均通过。目标训练种子与源种子一一配对，因此本设计不能把种子间差异拆分为源策略或目标探索随机性的单独效应。

| 独立评审 | 实际核验 | 记录 |
|---|---|---|
| r1_prior，已有工作 | 逐项对照 V3、迁移学习文献、固定预算的解释和图示 | [已有工作评审](r1-prior.md) |
| r1_method，方法 | 从独立实现核验交互计费、SARSA 自举、起点配对、回合与随机流 | [方法评审](r1-method.md) |
| r1_replica，复现与反例 | 重训、重开、逐步复算轨迹、按位比较全部结果 | [复现评审](r1-reproduction.md) · [独立核查脚本](r1-replay.py) |

在项目根目录运行 `python -B reviews/r1-replay.py . --archived-results r1/results` 可重跑独立核查。研究数据和新命令见[R1 实验说明](../r1/README.md)。

## V3 归档复验

复验对应的源码为 [f2d583dbfd42](https://github.com/juglanshutao-sudo/codex-random/commit/f2d583dbfd42d582cc44620265dad71307a34719)。审查范围、实验和已知边界见各位评审者的原始记录。

- [final.md](final.md)
- [peer-v1.md](peer-v1.md)
