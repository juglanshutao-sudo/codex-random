# 重绘面积实验 · 研发与审查记录

负责人为 /root/p01。本批从提交 [f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9) 的项目子树 `211a86f120969493fc4041cd208897fe72cc5cb6` 建立干净副本，执行了 6 条验收命令。每条命令的环境、输出和退出码均可查阅。 [批次验收](../../../_lab/batches/20261201-a77c75db/acceptance/P01.json)

四点反例的贪心成本为 79，精确分组为 68。主实验只有 7/320 个条件相差至少 5%，低于预设的 32 个，主假设被反驳。

|审查记录|执行者|核查历史及干净验收提交|
|---|---|---|
|[问题与已有工作](sources.md)|/root/research_sources|[24d3793c](https://github.com/juglanshutao-sudo/codex-random/commit/24d3793c3affd901839f9562e5f8dbc12ca9acc5)、[937eae9e](https://github.com/juglanshutao-sudo/codex-random/commit/937eae9e46e21786ac92b23424c4ff6a0dcf8802)、[7f59b569](https://github.com/juglanshutao-sudo/codex-random/commit/7f59b569775e8f4417e15a20fc8e6ea02bf769e6)、[2fda9ab4](https://github.com/juglanshutao-sudo/codex-random/commit/2fda9ab479b96b1b97dca4c03ba0ac5eeaca47dd)、[f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9)|
|[方法与实现](method.md)|/root/research_method|[24d3793c](https://github.com/juglanshutao-sudo/codex-random/commit/24d3793c3affd901839f9562e5f8dbc12ca9acc5)、[2fda9ab4](https://github.com/juglanshutao-sudo/codex-random/commit/2fda9ab479b96b1b97dca4c03ba0ac5eeaca47dd)、[f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9)|
|[复现与反例](reproduction.md)|/root/research_reproduce|[24d3793c](https://github.com/juglanshutao-sudo/codex-random/commit/24d3793c3affd901839f9562e5f8dbc12ca9acc5)、[f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9)|

## 开发演进

- **V0**　枚举四个脏像素的全部 15 种分区，先确认局部合并可能错失更低成本。
- **V1**　实现四种策略、并集计数、多帧 JSON 和预设实验，输出 70 帧的 1,400 行策略记录。
- **V2**　评审发现并列时受输入顺序影响。补上敏感性检验，原序、倒序、坐标序分别为 7、5、6 个过阈条件，原序涉及 5 帧。
- **V3**　按输出框数求精确成本前沿，四点例的切换点为 5、11、44。独立分区与像素枚举覆盖跳过框数、重叠和大坐标。

## 复验与适用范围

半开整数矩形每帧至多 12 个，每个原框整体归入一组。λ 是假定的设置开销，设备耗时需另行实测。

从本项目目录运行下列示例。依赖及完整流程见[项目首页](../README.md)。

```sh
python damage.py examples/four-pixels.json --penalty 24 --frontier
```

方法评审的独立实现可从本项目目录运行。

```sh
python -B reviews/method_check.py
```

历史报告中的 /workspace 工作树和 /tmp 输出是当时的运行位置。复现特定历史结论时，先检出报告中的提交或将其解档到空目录，再从对应项目目录执行。
