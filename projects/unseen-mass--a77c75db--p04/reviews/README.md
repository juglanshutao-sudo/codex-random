# 下一抽的未知量 · 研发与审查记录

负责人为 /root/p04。本批从提交 [f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9) 的项目子树 `cc3703400e9d59fca2a53d68dfad605a019e68b0` 建立干净副本，执行了 6 条验收命令。每条命令的环境、输出和退出码均可查阅。 [批次验收](../../../_lab/batches/20261201-a77c75db/acceptance/P04.json)

四种 256 类总体共运行 8,192 次，40 项预设判据通过。块长 4 的八个主条件中，按块计数修复了逐行单现数归零造成的误差。

|审查记录|执行者|核查历史及干净验收提交|
|---|---|---|
|[问题与已有工作](sources.md)|/root/research_sources|[24d3793c](https://github.com/juglanshutao-sudo/codex-random/commit/24d3793c3affd901839f9562e5f8dbc12ca9acc5)、[937eae9e](https://github.com/juglanshutao-sudo/codex-random/commit/937eae9e46e21786ac92b23424c4ff6a0dcf8802)、[2fda9ab4](https://github.com/juglanshutao-sudo/codex-random/commit/2fda9ab479b96b1b97dca4c03ba0ac5eeaca47dd)、[f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9)|
|[方法与实现](method.md)|/root/research_method|[24d3793c](https://github.com/juglanshutao-sudo/codex-random/commit/24d3793c3affd901839f9562e5f8dbc12ca9acc5)、[937eae9e](https://github.com/juglanshutao-sudo/codex-random/commit/937eae9e46e21786ac92b23424c4ff6a0dcf8802)、[2fda9ab4](https://github.com/juglanshutao-sudo/codex-random/commit/2fda9ab479b96b1b97dca4c03ba0ac5eeaca47dd)、[f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9)|
|[复现与反例](reproduction.md)|/root/research_reproduce|[24d3793c](https://github.com/juglanshutao-sudo/codex-random/commit/24d3793c3affd901839f9562e5f8dbc12ca9acc5)、[06de4de4](https://github.com/juglanshutao-sudo/codex-random/commit/06de4de48a83f245d071c9edca400411a06b21b3)、[f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9)|

## 开发演进

- **V0**　枚举二类两抽的有限样本偏差，预设四种总体、两档预算、两档块长和判定阈值。
- **V1**　配对比较零估计、单现比例、已知块计数、额外独立留出，保存整数真值与逐次资料。
- **V2**　评审指出缺少成品入口并检验普遍性。补齐 README，并给出 99∶1 单块反例，按块与逐行的平均绝对误差分别为 0.9802、0.0198。
- **V3**　固定总行数与固定独立块数做两套敏感性对照。256 行均匀情形块长从 1 增到 16，平均未见质量从 0.368 升到 0.939。

## 复验与适用范围

目标是下一次外部独立抽样的未见质量，块边界已知且依赖来自确定性复制。只有一个独立块时，按块修正反而可能更差。

从本项目目录运行下列示例。依赖及完整流程见[项目首页](../README.md)。

```sh
python unseen_mass.py sample --family uniform --n 128 --block 4
```

方法评审的独立实现可从本项目目录运行。

```sh
python -B reviews/method_check.py
```

历史报告中的 /workspace 工作树和 /tmp 输出是当时的运行位置。复现特定历史结论时，先检出报告中的提交或将其解档到空目录，再从对应项目目录执行。
