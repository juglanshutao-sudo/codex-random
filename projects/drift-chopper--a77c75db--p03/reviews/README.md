# 正反读数台 · 研发与审查记录

负责人为 /root/p03。本批从提交 [f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9) 的项目子树 `9db8efdca52037e43acdf18dee5f0828ca4c1a2e` 建立干净副本，执行了 5 条验收命令。每条命令的环境、输出和退出码均可查阅。 [批次验收](../../../_lab/batches/20261201-a77c75db/acceptance/P03.json)

末次读数迟到 1 秒时，时间校正把线性偏差从 0.25 µV 降到零，噪声方差由 0.25000 升到 0.25735 µV²。9 个条件下的 27 个方法结果均通过预设检验。

|审查记录|执行者|核查历史及干净验收提交|
|---|---|---|
|[问题与已有工作](sources.md)|/root/research_sources|[24d3793c](https://github.com/juglanshutao-sudo/codex-random/commit/24d3793c3affd901839f9562e5f8dbc12ca9acc5)、[937eae9e](https://github.com/juglanshutao-sudo/codex-random/commit/937eae9e46e21786ac92b23424c4ff6a0dcf8802)、[2fda9ab4](https://github.com/juglanshutao-sudo/codex-random/commit/2fda9ab479b96b1b97dca4c03ba0ac5eeaca47dd)、[f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9)|
|[方法与实现](method.md)|/root/research_method|[24d3793c](https://github.com/juglanshutao-sudo/codex-random/commit/24d3793c3affd901839f9562e5f8dbc12ca9acc5)、[2fda9ab4](https://github.com/juglanshutao-sudo/codex-random/commit/2fda9ab479b96b1b97dca4c03ba0ac5eeaca47dd)、[f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9)|
|[复现与反例](reproduction.md)|/root/research_reproduce|[24d3793c](https://github.com/juglanshutao-sudo/codex-random/commit/24d3793c3affd901839f9562e5f8dbc12ca9acc5)、[f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9)|

## 开发演进

- **V0**　用有理数消元从单位输入恢复权重，等间隔和延时算例方差因子为 1/4、35/136。
- **V1**　完成 ABAB/ABBA 四行 CSV 分析和配对噪声实验，输出时刻矩证书及等权、校正的误差。
- **V2**　依据评审明确两斜率分界只对线性漂移成立，并列出 q=−1/11 时误差排序逆转的可算例。
- **V3**　固定三秒窗逐一扫描 19 点，比较同预算下偏差与方差。独立 SVD 复算 162 项指标，最大偏离 1.33×10⁻¹⁴。

## 复验与适用范围

等权与时间校正的均方误差分界只适用于 q=0。噪声独立同方差，实机的换向瞬态、协方差与仪器热漂仍需测量。

从本项目目录运行下列示例。依赖及完整流程见[项目首页](../README.md)。

```sh
python drift.py analyze examples/delayed-abba.csv --sigma 1
```

方法评审的独立实现可从本项目目录运行。

```sh
python -B reviews/method_check.py
```

历史报告中的 /workspace 工作树和 /tmp 输出是当时的运行位置。复现特定历史结论时，先检出报告中的提交或将其解档到空目录，再从对应项目目录执行。
