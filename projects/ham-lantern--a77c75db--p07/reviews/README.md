# 旧图逐点校样 · 研发与审查记录

负责人为 /root/p07。本批从提交 [f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9) 的项目子树 `0748b2b72caae3528e41e9f3b55769365cf1f07a` 建立干净副本，执行了 5 条验收命令。每条命令的环境、输出和退出码均可查阅。 [批次验收](../../../_lab/batches/20261201-a77c75db/acceptance/P07.json)

分别追出 RGB 最后写入的像素及平面行。原创图与 FFmpeg 对照 60,216 个 RGB 字节，Aminet 历史图对照 491,520 字节，全部相符。

|审查记录|执行者|核查历史及干净验收提交|
|---|---|---|
|[独立功能与交付审查](functional.md)|/root/media_tools_review|[8cfaed5f](https://github.com/juglanshutao-sudo/codex-random/commit/8cfaed5f7d8c87399ab8e6e7f54f134a16c8c179)、[72152d20](https://github.com/juglanshutao-sudo/codex-random/commit/72152d20bef5a329585e90e912ba29567449b69d)、[ad9e9f30](https://github.com/juglanshutao-sudo/codex-random/commit/ad9e9f3057c672c21e5fcdd45324d1e73855425d)、[f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9)|

## 开发演进

- **V0**　用两张 4×2 手算图检验逐分量继承、换行复位及压缩／未压缩输入。
- **V1**　贯通 IFF 解析、位平面重组、逐点谱系和 PNG 导出，核对原创的 193×104 港口样本。
- **V2**　评审指出有活动 CRNG 的作品会被误当静态图。现区分不活动 CRNG，拒绝活动、损坏和不支持的动态调色块。
- **V3**　扩展到历史 A4000T HAM6，解压独立来源并与 FFmpeg 全图逐字节比对，保留原件和像素哈希。

## 复验与适用范围

仅支持明确标记的静态六平面 HAM ILBM。历史验证只覆盖一份真实样本，色彩未在 Amiga 硬件上校准。

从本项目目录运行下列示例。依赖及完整流程见[项目首页](../README.md)。

```sh
python ham_lantern.py trace examples/harbor.iff 82 40
```

独立功能探针以当前目录为输入。

```sh
python -B reviews/functional_check.py .
```

历史报告中的 /workspace 工作树和 /tmp 输出是当时的运行位置。复现特定历史结论时，先检出报告中的提交或将其解档到空目录，再从对应项目目录执行。
