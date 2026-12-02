# 字幕时码校样 · 研发与审查记录

负责人为 /root/p05。本批从提交 [ad9e9f30](https://github.com/juglanshutao-sudo/codex-random/commit/ad9e9f3057c672c21e5fcdd45324d1e73855425d) 的项目子树 `4f2f03bf1469903a094ed731e70e63f57f6734c6` 建立干净副本，执行了 6 条验收命令。每条命令的环境、输出和退出码均可查阅。 [批次验收](../../../_lab/batches/20261201-a77c75db/acceptance/P05.json)

第 9、13 行修复后得到与正确原稿逐字节相同的 203 字节，二次计划为零项。正常双声叠置可按单轨交付要求单独提示。

|审查记录|执行者|核查历史及干净验收提交|
|---|---|---|
|[独立功能与交付审查](functional.md)|/root/media_tools_review|[8cfaed5f](https://github.com/juglanshutao-sudo/codex-random/commit/8cfaed5f7d8c87399ab8e6e7f54f134a16c8c179)、[72152d20](https://github.com/juglanshutao-sudo/codex-random/commit/72152d20bef5a329585e90e912ba29567449b69d)、[ad9e9f30](https://github.com/juglanshutao-sudo/codex-random/commit/ad9e9f3057c672c21e5fcdd45324d1e73855425d)|

## 开发演进

- **V0**　用 FFmpeg 实测 WebVTT 往返丢失样式、备注和标识，选择编辑原始时间行。
- **V1**　增加检查、按摘要出计划、逐行批准和排他发布，黄金样本逐字节一致，第二次无修复。
- **V2**　独立评审发现 STYLE、REGION 和 NOTE 可以充当 cue 标识。增加严格时间行与歧义备注区分，保留不应修改的字节。
- **V3**　单轨冲突检查跟踪结束最晚的已见区间。用 200 个乱序区间与穷举对照，能找出被更短字幕隔开的重叠。

## 复验与适用范围

自动修复仅涉及确定的时间标点，不评估语义和声画同步。NOTE 后接模糊的坏时码需手工判断。

从本项目目录运行下列示例。依赖及完整流程见[项目首页](../README.md)。

```sh
python3 verify_demo.py
```

独立功能探针以当前目录为输入。

```sh
python -B reviews/functional_check.py .
```

历史报告中的 /workspace 工作树和 /tmp 输出是当时的运行位置。复现特定历史结论时，先检出报告中的提交或将其解档到空目录，再从对应项目目录执行。
