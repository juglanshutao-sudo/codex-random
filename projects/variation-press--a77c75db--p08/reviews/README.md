# 棋谱变例拆页 · 研发与审查记录

负责人为 /root/p08。本批从提交 [f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9) 的项目子树 `2c41a44ea84a302db36a31a88ed2eed3d7b75aff` 建立干净副本，执行了 5 条验收命令。每条命令的环境、输出和退出码均可查阅。 [批次验收](../../../_lab/batches/20261201-a77c75db/acceptance/P08.json)

三份自编棋谱导出 9 份题面与配对解答和索引，共 19 文件。36 局固定种子棋谱的 216 条变例均可回到原树并重放。

|审查记录|执行者|核查历史及干净验收提交|
|---|---|---|
|[独立功能与交付审查](functional.md)|/root/media_tools_review|[8cfaed5f](https://github.com/juglanshutao-sudo/codex-random/commit/8cfaed5f7d8c87399ab8e6e7f54f134a16c8c179)、[72152d20](https://github.com/juglanshutao-sudo/codex-random/commit/72152d20bef5a329585e90e912ba29567449b69d)、[ad9e9f30](https://github.com/juglanshutao-sudo/codex-random/commit/ad9e9f3057c672c21e5fcdd45324d1e73855425d)、[f7ccb523](https://github.com/juglanshutao-sudo/codex-random/commit/f7ccb523ed5a40e7538e4f345d66d1fb4e3d3bc9)|

## 开发演进

- **V0**　用双层变化核对分支起点和终局，并复现宽容解析器略过未知词的现象。
- **V1**　严格切词并解析多局，导出 FEN 题面、解答与原路索引，三局样例覆盖易位、吃过路兵和升变。
- **V2**　评审找出 1.e4 e5* 紧邻结束标记的合法文件被拒。独立识别自终止的星号并验证生成内容。
- **V3**　加入同岔口 trace、严格 FEN 的吃过路兵格和原创树覆盖对照，216 个路径的起点、逐着和终局均吻合。

## 复验与适用范围

适用于标准国际象棋的 SAN 与 RAV；来源对应输入的确切字节。随机对照限八个半回合，特殊着另用手工样本。

从本项目目录运行下列示例。依赖及完整流程见[项目首页](../README.md)。

```sh
python variation_press.py verify examples/lesson.pgn examples/book
```

独立功能探针以当前目录为输入。

```sh
python -B reviews/functional_check.py .
```

历史报告中的 /workspace 工作树和 /tmp 输出是当时的运行位置。复现特定历史结论时，先检出报告中的提交或将其解档到空目录，再从对应项目目录执行。
