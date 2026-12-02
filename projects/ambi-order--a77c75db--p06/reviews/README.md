# 声场换序台 · 研发与审查记录

负责人为 /root/p06。本批从提交 [f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9) 的项目子树 `a0f8de60c75ef8d9a112fb265cd05143afd944f7` 建立干净副本，执行了 6 条验收命令。每条命令的环境、输出和退出码均可查阅。 [批次验收](../../../_lab/batches/20261201-a77c75db/acceptance/P06.json)

四轨换序并量化 W 增益，独立解码示例 144,000 个采样无差异。两向各穷举 65,536 个 16 位 W 码位，首次转换均吻合十进制参照。

|审查记录|执行者|核查历史及干净验收提交|
|---|---|---|
|[独立功能与交付审查](functional.md)|/root/media_tools_review|[8cfaed5f](https://github.com/juglanshutao-sudo/codex-random/commit/8cfaed5f7d8c87399ab8e6e7f54f134a16c8c179)、[72152d20](https://github.com/juglanshutao-sudo/codex-random/commit/72152d20bef5a329585e90e912ba29567449b69d)、[ad9e9f30](https://github.com/juglanshutao-sudo/codex-random/commit/ad9e9f3057c672c21e5fcdd45324d1e73855425d)、[f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9)|

## 开发演进

- **V0**　对六个方向向量用 Decimal 与 FFmpeg pan 交叉检查，发现 32 位浮点舍入的 1 LSB 反例。
- **V1**　实现 16/24/32 位扫描、转换与逐帧审计，默认拒绝削波并保护已有输出。
- **V2**　评审提交 data 在 fmt 之前的 WAV。现按容器顺序拒绝 scan/convert，允许合法位置的未知块，出错时未发布文件。
- **V3**　双向穷举 16 位 W 并保留 24/32 位定向精度样例。反转 AmbiX 首程时有 19,195 个 W 码位相差 1 LSB。

## 复验与适用范围

限一阶四轨整数 PCM WAV；必须指定 FuMa 或 AmbiX。默认拒绝削波，反向量化可产生 1 LSB 往返差。

从本项目目录运行下列示例。依赖及完整流程见[项目首页](../README.md)。

```sh
python3 ambi_order.py scan examples/linecheck-fuma.wav --from fuma
```

独立功能探针以当前目录为输入。

```sh
python -B reviews/functional_check.py .
```

历史报告中的 /workspace 工作树和 /tmp 输出是当时的运行位置。复现特定历史结论时，先检出报告中的提交或将其解档到空目录，再从对应项目目录执行。
