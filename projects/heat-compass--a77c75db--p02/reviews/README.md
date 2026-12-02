# 热场罗盘 · 研发与审查记录

负责人为 /root/p02。本批从提交 [f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9) 的项目子树 `826bf1a55c26eff855fc63e6ff8f22530d7de732` 建立干净副本，执行了 5 条验收命令。每条命令的环境、输出和退出码均可查阅。 [批次验收](../../../_lab/batches/20261201-a77c75db/acceptance/P02.json)

等波长的 (5,0) 与 (4,3) 各自调谐时实测收敛阶为 4.0066、4.0035，交换比例降到约二阶。两方向混合场也回到二阶。

|审查记录|执行者|核查历史及干净验收提交|
|---|---|---|
|[问题与已有工作](sources.md)|/root/research_sources|[24d3793c](https://github.com/juglanshutao-sudo/codex-random/commit/24d3793c3affd901839f9562e5f8dbc12ca9acc5)、[937eae9e](https://github.com/juglanshutao-sudo/codex-random/commit/937eae9e46e21786ac92b23424c4ff6a0dcf8802)、[6d0077e2](https://github.com/juglanshutao-sudo/codex-random/commit/6d0077e24ef3a88473401361dd02474d7b60b7e7)、[2fda9ab4](https://github.com/juglanshutao-sudo/codex-random/commit/2fda9ab479b96b1b97dca4c03ba0ac5eeaca47dd)、[aadfa7b1](https://github.com/juglanshutao-sudo/codex-random/commit/aadfa7b11dd8d28982f952a9240687760b010626)、[7f59b569](https://github.com/juglanshutao-sudo/codex-random/commit/7f59b569775e8f4417e15a20fc8e6ea02bf769e6)、[f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9)|
|[方法与实现](method.md)|/root/research_method|[24d3793c](https://github.com/juglanshutao-sudo/codex-random/commit/24d3793c3affd901839f9562e5f8dbc12ca9acc5)、[504c9497](https://github.com/juglanshutao-sudo/codex-random/commit/504c94970d97f205a1e3d0f11ab842ce50a6b3ae)、[aadfa7b1](https://github.com/juglanshutao-sudo/codex-random/commit/aadfa7b11dd8d28982f952a9240687760b010626)、[937eae9e](https://github.com/juglanshutao-sudo/codex-random/commit/937eae9e46e21786ac92b23424c4ff6a0dcf8802)、[7f59b569](https://github.com/juglanshutao-sudo/codex-random/commit/7f59b569775e8f4417e15a20fc8e6ea02bf769e6)、[f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9)|
|[复现与反例](reproduction.md)|/root/research_reproduce|[24d3793c](https://github.com/juglanshutao-sudo/codex-random/commit/24d3793c3affd901839f9562e5f8dbc12ca9acc5)、[06de4de4](https://github.com/juglanshutao-sudo/codex-random/commit/06de4de48a83f245d071c9edca400411a06b21b3)、[f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9)|

## 开发演进

- **V0**　用标量放大因子生成 18 个预测，两个调谐条件细网格阶数约 4.002。
- **V1**　在实际二维数组上实现四个推进器，生成单模、混合场和棋盘扰动三组数据。
- **V2**　评审将隐式法输出阶数改为 99 后发现旧验收器漏检，现重算各相邻网格阶数，116 个逐行篡改均被识别。补充 Chu 已有结果与归档时间。
- **V3**　引入等波长旋转和严格对齐的整数步。独立程序复核 108 个主条件、8 个旋转条件、1,458 个边界观测。

## 复验与适用范围

限常系数周期方格、固定可分辨低频和等终时。标量预测较早入库，完整接受窗文本在主实验以后归档。

从本项目目录运行下列示例。依赖及完整流程见[项目首页](../README.md)。

```sh
python heat_compass.py probe --mode 2 1 --ratio tuned --base-grid 24 --base-steps 12
```

方法评审的独立实现可从本项目目录运行。

```sh
python -B reviews/method_check.py
python -B reviews/method_orders.py
```

历史报告中的 /workspace 工作树和 /tmp 输出是当时的运行位置。复现特定历史结论时，先检出报告中的提交或将其解档到空目录，再从对应项目目录执行。
