# 16 项自主研发交付 · 20261202-a83f6b

已通过独立验收 **16/16**，其中探索研究 **4 项**（目标 4 项），有直接需求依据的项目 **5 项**（目标 4 项）。项目按共同登记号 722–737 排列。

[共同登记](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261202-a83f6b) · [立项及历史避重](research/decisions.md) · [环境与依赖](environment.md) · [仓库分类索引](https://github.com/juglanshutao-sudo/codex-random/blob/main/_lab/catalog/README.md)

想先体验一项游戏，可从 **P09 Cord Exchange** 的最后一班开始，对照两种接线顺序。想先看一个研究反例，可看 **P04 Spoke Fork** 的 800 N 算例。需要实用软件时，可用 **P08 Grade Parcel** 配套示例做一次交接，再修改其中一个镜头重新验收。

| 槽位 | 类别及源码 | 能体验或复核什么 | 状态 | 实物与审查 |
|---|---|---|---|---|
| P01 | 探索研究 · [Clock Corridor](../../../clock-corridor--a83f6b--p01/) | 在同底延迟的模拟链路上，32 次探测把 p95 误差从 649 μs 降到 310.5 μs。固定方向偏差仍可保留。 | 已交付 | [样例或证据](../../../clock-corridor--a83f6b--p01/docs/analytic-benchmark.md) · [冻结源码](https://github.com/juglanshutao-sudo/codex-random/tree/e4c9ef5b554f68e864c5495c625881614935427b/clock-corridor--a83f6b--p01) · [独立报告](../../../clock-corridor--a83f6b--p01/docs/reviews/README.md) |
| P02 | 探索研究 · [Pattern Berth](../../../pattern-berth--a83f6b--p02/) | 用相同货物改变到货顺序。小件先到时每百件省 22.71 箱，随机排列则多用 0.89 箱（大件概率 1/2）。 | 已交付 | [样例或证据](../../../pattern-berth--a83f6b--p02/evidence/v3/report.md) · [冻结源码](https://github.com/juglanshutao-sudo/codex-random/tree/1a2ce00c1084bcb737114e9d6b3a7d58231e3df1/pattern-berth--a83f6b--p02) · [独立报告](../../../pattern-berth--a83f6b--p02/docs/reviews/README.md) |
| P03 | 探索研究 · [House Step](../../../house-step--a83f6b--p03/) | 逐项重放 99,708 次增席和六种固定平局顺序。ABC 顺序下最大余数法出现 2,990 次失席。 | 已交付 | [样例或证据](../../../house-step--a83f6b--p03/evidence/v3/summary.json) · [冻结源码](https://github.com/juglanshutao-sudo/codex-random/tree/73e974402a71175cafbbeaed0cbe65ceed235de7/house-step--a83f6b--p03) · [独立报告](../../../house-step--a83f6b--p03/docs/reviews/README.md) |
| P04 | 探索研究 · [Spoke Fork](../../../spoke-fork--a83f6b--p04/) | 在张力真值 800 N 的合成算例中，跨距高估 5% 足以反演出 882 N，拟合残差仍接近零。 | 已交付 | [样例或证据](../../../spoke-fork--a83f6b--p04/docs/bounded-geometry.md) · [冻结源码](https://github.com/juglanshutao-sudo/codex-random/tree/2b47754d4104ef5ed782dd3c922630695e1fb8ad/spoke-fork--a83f6b--p04) · [独立报告](../../../spoke-fork--a83f6b--p04/docs/reviews/README.md) |
| P05 | 实用软件 · [Turn Rest](../../../turn-rest--a83f6b--p05/) | 把分谱中的实际延音计入发声区间，可追到具体声部和音符，复核改版后的翻页位置。 | 已交付 | [样例或证据](../../../turn-rest--a83f6b--p05/evidence/editions.txt) · [冻结源码](https://github.com/juglanshutao-sudo/codex-random/tree/ad6a9ebb64bed04ecdeae14ad0c33abf55ee7e34/turn-rest--a83f6b--p05) · [独立报告](../../../turn-rest--a83f6b--p05/docs/reviews/README.md) |
| P06 | 实用软件 · [Catalog Mender](../../../catalog-mender--a83f6b--p06/) | 从撤回到恢复一条上下文复数译文。模糊候选等待译者确认，导出可用 GNU msgfmt 编译。 | 已交付 | [样例或证据](../../../catalog-mender--a83f6b--p06/examples/history.json) · [冻结源码](https://github.com/juglanshutao-sudo/codex-random/tree/67088ef58f44bc36be005751cc8e7305bbcc3f8a/catalog-mender--a83f6b--p06) · [独立报告](../../../catalog-mender--a83f6b--p06/docs/reviews/README.md) |
| P07 | 实用软件 · [Reciprocal Log](../../../reciprocal-log--a83f6b--p07/) | 在四份公开竞赛日志的 14,281 行中互证 9 次通联；重复时间戳还可查看各自的配对歧义。 | 已交付 | [样例或证据](../../../reciprocal-log--a83f6b--p07/evidence/v3-dense.txt) · [冻结源码](https://github.com/juglanshutao-sudo/codex-random/tree/2cab70e286008143cab814abb6dedaa1a326a0fd/reciprocal-log--a83f6b--p07) · [独立报告](../../../reciprocal-log--a83f6b--p07/docs/reviews/README.md) |
| P08 | 实用软件 · [Grade Parcel](../../../grade-parcel--a83f6b--p08/) | 抽出逐镜头 ASC CDL，接收端可对照原始镜头表识别错配。用 OpenColorIO 实读文件和像素变换。 | 已交付 | [样例或证据](../../../grade-parcel--a83f6b--p08/evidence/v3-receipt.txt) · [冻结源码](https://github.com/juglanshutao-sudo/codex-random/tree/5d2944e7b81d9797a48ca575af9ea6d4ddd57476/grade-parcel--a83f6b--p08) · [独立报告](../../../grade-parcel--a83f6b--p08/docs/reviews/README.md) |
| P09 | 游戏 · [Cord Exchange](../../../cord-exchange--a83f6b--p09/) | 亲手用两对插绳调度。先接车站 22 拍且无需回拨，先接邮局 24 拍并有一次回拨，四通电话均接通。 | 已交付 | [样例或证据](../../../cord-exchange--a83f6b--p09/evidence/dispatch-comparison.png) · [冻结源码](https://github.com/juglanshutao-sudo/codex-random/tree/054289f858d4b6bf41ec82877cdad407a9b5d98a/cord-exchange--a83f6b--p09) · [独立报告](../../../cord-exchange--a83f6b--p09/docs/reviews/README.md) |
| P10 | 游戏 · [Relay Hex](../../../relay-hex--a83f6b--p10/) | 走子、交换开局、回看棋谱。固定战术样本中，电脑找到 37/37 个两威胁胜着，已逐招核对 875 个回复。 | 已交付 | [样例或证据](../../../relay-hex--a83f6b--p10/evidence/desktop.png) · [冻结源码](https://github.com/juglanshutao-sudo/codex-random/tree/ab995157690c1403b587d3f289f974c13ac896a2/relay-hex--a83f6b--p10) · [独立报告](../../../relay-hex--a83f6b--p10/docs/reviews/README.md) |
| P11 | 创作工具 · [Filter Folio](../../../filter-folio--a83f6b--p11/) | 把两幅灰度图编到一张图里，再从色校样检验串扰。同一模拟观察器下，三种方案的联合 RMSE 可直接比较。 | 已交付 | [样例或证据](../../../filter-folio--a83f6b--p11/preview.png) · [冻结源码](https://github.com/juglanshutao-sudo/codex-random/tree/cb40cc9206640258c083aab5fb85c04cc40772e1/filter-folio--a83f6b--p11) · [独立报告](../../../filter-folio--a83f6b--p11/docs/reviews/README.md) |
| P12 | 声音作品 · [Cadence Ribbon](../../../cadence-ribbon--a83f6b--p12/) | 比较《Bobbin》错相和匀速两种无损录音：第 32 拍右手领先 712 ms，两版都在 29 秒落回同一拍。 | 已交付 | [样例或证据](../../../cadence-ribbon--a83f6b--p12/listen/study/bobbin-phase.flac) · [冻结源码](https://github.com/juglanshutao-sudo/codex-random/tree/4fe9ff84801cda0991c820164bb22e09619cfa72/cadence-ribbon--a83f6b--p12) · [独立报告](../../../cadence-ribbon--a83f6b--p12/docs/reviews/README.md) |
| P13 | 基础系统 · [Clause Court](../../../clause-court--a83f6b--p13/) | 在同一排练约束中找到三个相互重叠或独立的极小矛盾，每个都有可逐条删除验证的证书。 | 已交付 | [样例或证据](../../../clause-court--a83f6b--p13/evidence/v3-rehearsal.txt) · [冻结源码](https://github.com/juglanshutao-sudo/codex-random/tree/f0cdb27304aeae7cfe934da8e1bcbde49000121d/clause-court--a83f6b--p13) · [独立报告](../../../clause-court--a83f6b--p13/docs/reviews/README.md) |
| P14 | 基础系统 · [Rate Rehearsal](../../../rate-rehearsal--a83f6b--p14/) | 把示例从 10 个专用 FIFO 槽降至最少 6 个。限制搜索只展开一个前缀时，工具如实给出 5–10 的界。 | 已交付 | [样例或证据](../../../rate-rehearsal--a83f6b--p14/evidence/batching.txt) · [冻结源码](https://github.com/juglanshutao-sudo/codex-random/tree/189c2a349ab558105cf956681fbf9bb2d235f15b/rate-rehearsal--a83f6b--p14) · [独立报告](../../../rate-rehearsal--a83f6b--p14/docs/reviews/README.md) |
| P15 | 机器学习应用 · [Cadence Gears](../../../cadence-gears--a83f6b--p15/) | 在 12 段留出合成骑行中，28 个可定位的换挡区间均覆盖真值，中位宽 0.8 秒；另有 8 个时段被中断。 | 已交付 | [样例或证据](../../../cadence-gears--a83f6b--p15/evidence/v3/summary.json) · [冻结源码](https://github.com/juglanshutao-sudo/codex-random/tree/c40c8d95d4fd4a17ebcea1a1f7b5f85fbd34792f/cadence-gears--a83f6b--p15) · [独立报告](../../../cadence-gears--a83f6b--p15/docs/reviews/README.md) |
| P16 | 创作工具 · [Shadow Foundry](../../../shadow-foundry--a83f6b--p16/) | 保留一处互相矛盾的剪影标记，只补一个正面像素就能重建。Blender 回读新增的两个体素及全部 83 条投影射线。 | 已交付 | [样例或证据](../../../shadow-foundry--a83f6b--p16/docs/support-proof.png) · [冻结源码](https://github.com/juglanshutao-sudo/codex-random/tree/6cd512938c3aff67b1a11e135bf7e84e61f646f9/shadow-foundry--a83f6b--p16) · [独立报告](../../../shadow-foundry--a83f6b--p16/docs/reviews/README.md) |

## 怎样复现

从仓库根目录运行。逐项目依赖和完整测试见上表源码页。以下脚本会临时创建导出目录并在结束时删除。

```sh
python -B _lab/batches/20261202-a83f6b/replay.py
python -B _lab/batches/20261202-a83f6b/verify.py --release
```

[入口回放脚本](replay.py) · [两次完整回放得到的相同结果](replay-results.json) · [验收规则](verify.py) · [独立交接复现记录](handover.md)

## 团队、证据与外推范围

主智能体负责登记、源码冻结和 Git 整合。16 名项目负责人按六个子任务槽分波工作。四项研究各有文献、方法、复现三项独立评审，其余每项一项独立评审。当前归档了 24 项针对最终源码的评审结论。每份报告注明输入、工具、版本和边界。

直接需求计入 P05 分谱翻页、P06 译文目录更新、P07 赛事日志核对、P08 调色交接和 P15 骑行档位复盘。项目 README 保留来源。外部数据验证和模型内验证的范围不同：P07 用公开赛事日志，P04 使用模拟频谱，P11 使用模拟滤色响应，P15 的实骑资料缺少逐时刻的真实齿比标签。浏览器游戏在 Chromium 桌面和触控模拟上运行。音频核对使用解码、波形与软件播放。

## GitHub 保存与回读

完整代码、实物和审查文件已整合到 [main 提交 b8b02138d2](https://github.com/juglanshutao-sudo/codex-random/commit/b8b02138d295b3b7c8538eea9a144f4079c4b009)。回读时检查了本批目录及全局索引；每项冻结源码、最终项目目录和证据文件的映射保存在[交付回执](delivery.json)。批次分支为 [lab/20261202-a83f6b](https://github.com/juglanshutao-sudo/codex-random/tree/lab/20261202-a83f6b)。
共同登记的 16 条记录均已更新为 `completed` 并从远端重新读取。[冻结登记记录](https://github.com/juglanshutao-sudo/codex-random/tree/5dcd29a5b031e736ef86b1c828b7fb69d66a0671/registry/20261202-a83f6b)
