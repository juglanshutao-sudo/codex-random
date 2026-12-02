# 自主研发实验室 · 20261201-fd6c785e3e

本批包含艺术、游戏、实用软件、创作工具、AI 工作流、工程科研和基础系统七类作品。先玩 [Echo Conservatory](../../../echo-conservatory--fd6--p12/)，再打开 [Four Corners 乐谱](../../../four-corners--fd6--p09/demo/four-corners.pdf) 和[合奏音轨](../../../four-corners--fd6--p09/demo/square.mp3)。要复核工程结果，可从 [Anchor Retime 的字幕验证](../../../anchor-retime--fd6--p07/) 或 [Disparity Horizon 的覆盖率研究](../../../disparity-horizon--fd6--p04/) 开始。

| 项目 | 类别 | 可体验或复核的结果 | 状态和入口 |
|---|---|---|---|
| P01 · [Rate Reversal · 比率折面](../../../rate-reversal--fd6--p01/) | F | 7,500 个含隐藏分层的配置中给出 2,920 个方向判定，错误数为零。还能检查更换标准人群时的转折点。 | 独立复验通过 · [成果](../../../rate-reversal--fd6--p01/data/mix.json) · [评审](../../../rate-reversal--fd6--p01/REVIEW.md) |
| P02 · [随停置信带 · Stopping Ledger](../../../stopping-ledger--fd6--p02/) | F | 同一枚公平硬币的试验设 91 次查看机会，固定区间的越界概率为 20.83%，混合置信序列为 1.97%。 | 独立复验通过 · [成果](../../../stopping-ledger--fd6--p02/evidence/dependence.csv) · [评审](../../../stopping-ledger--fd6--p02/REVIEW.md) |
| P03 · [Counter Eclipse · 饱和计数器双解](../../../counter-eclipse--fd6--p03/) | F | 5,280 行模拟试验分离两种通量。等观测时间下还保留了全程衰减优于分段曝光的反例。 | 独立复验通过 · [成果](../../../counter-eclipse--fd6--p03/FINITE_COUNTS.md) · [评审](../../../counter-eclipse--fd6--p03/REVIEW.md) |
| P04 · [Disparity Horizon · 视差测距的无界置信集](../../../disparity-horizon--fd6--p04/) | F | 196,608 次配对模拟中，反演区间覆盖 95.01%，delta 区间覆盖 86.39%。可查看无界区间的代价。 | 独立复验通过 · [成果](../../../disparity-horizon--fd6--p04/PHASES.md) · [评审](../../../disparity-horizon--fd6--p04/REVIEW.md) |
| P05 · [Blorb Atlas · 交互小说资源预检](../../../blorb-atlas--fd6--p05/) | C | 沿 Glk 资源号定位到物理块，直接导出的四个资源与 blorbtool 逐字节一致。 | 独立复验通过 · [成果](../../../blorb-atlas--fd6--p05/evidence/v3-exports.json) · [评审](../../../blorb-atlas--fd6--p05/REVIEW.md) |
| P06 · [Bead Partition](../../../bead-partition--fd6--p06/) | C | 查看分组重叠、遗漏及来源，再交给原生 GROMACS 2025.2 重开核对。 | 独立复验通过 · [成果](../../../bead-partition--fd6--p06/evidence/native-v3.json) · [评审](../../../bead-partition--fd6--p06/REVIEW.md) |
| P07 · [剪辑版本间的字幕重定时 · Anchor Retime](../../../anchor-retime--fd6--p07/) | D | 变速漂移校正同时保留逐词标记。七个独立观测的最大残差由 260 ms 降至 8 ms。 | 独立复验通过 · [成果](../../../anchor-retime--fd6--p07/evidence/observations-after.json) · [评审](../../../anchor-retime--fd6--p07/REVIEW.md) |
| P08 · [Shelf Return](../../../shelf-return--fd6--p08/) | C | 扫描九册，最少移动三册。按示例条码复扫，可找出缺书、架上多出的书和仍需移动的册数。 | 独立复验通过 · [成果](../../../shelf-return--fd6--p08/evidence/rescan-transcript.txt) · [评审](../../../shelf-return--fd6--p08/REVIEW.md) |
| P09 · [Four Corners](../../../four-corners--fd6--p09/) | A | 一首原创 16 小节形符歌，附四声部乐谱、合成合奏与分部练习音轨。 | 独立复验通过 · [成果](../../../four-corners--fd6--p09/demo/four-corners.pdf) · [评审](../../../four-corners--fd6--p09/REVIEW.md) |
| P10 · [Facet Ledger](../../../facet-ledger--fd6--p10/) | D | 25 道刻面切割可逐刀复放，交点约束、细小尺寸和可打印逐刀清单均可核查。 | 独立复验通过 · [成果](../../../facet-ledger--fd6--p10/evidence/meridian-sheet.pdf) · [评审](../../../facet-ledger--fd6--p10/REVIEW.md) |
| P11 · [Thunk Ledger](../../../thunk-ledger--fd6--p11/) | G | 同一菱形依赖下，按需与按名都得到 44，叶绑定分别开始求值一次和四次。 | 独立复验通过 · [成果](../../../thunk-ledger--fd6--p11/evidence/binder-profile.txt) · [评审](../../../thunk-ledger--fd6--p11/REVIEW.md) |
| P12 · [Echo Conservatory · 回声温室](../../../echo-conservatory--fd6--p12/) | B | 利用飞蛾趋向声音、蝾螈远离声音的规律解开七个房间。已保存 41 拍完整通关记录，支持行动预览、撤销和存档。 | 独立复验通过 · [成果](../../../echo-conservatory--fd6--p12/evidence/pocket-echo.png) · [评审](../../../echo-conservatory--fd6--p12/REVIEW.md) |
| P13 · [Spectral Still](../../../spectral-still--fd6--p13/) | D | 冻结录音频谱并编辑声谱时间线。音高、导出时长和瞬态扩散均有可重现的测量。 | 独立复验通过 · [成果](../../../spectral-still--fd6--p13/examples/thaw-marked.wav) · [评审](../../../spectral-still--fd6--p13/REVIEW.md) |
| P14 · [Label Council](../../../label-council--fd6--p14/) | E | 训练 EM 模型汇总标注。四名标注者复制同一来源时，414 个评分样本中出现 182 个高置信错误。 | 独立复验通过 · [成果](../../../label-council--fd6--p14/evidence/copied-pair-agreement.json) · [评审](../../../label-council--fd6--p14/REVIEW.md) |
| P15 · [Night Queue](../../../night-queue--fd6--p15/) | F | 八目标夜间计划选择五次曝光，得分 40。可复核每个目标的错过代价和延迟余量。 | 独立复验通过 · [成果](../../../night-queue--fd6--p15/evidence/margin.json) · [评审](../../../night-queue--fd6--p15/REVIEW.md) |
| P16 · [Bag Ledger](../../../bag-ledger--fd6--p16/) | G | 带类型的多重集查询逐算子解释重数，覆盖重复联结、空模式及超大计数。 | 独立复验通过 · [成果](../../../bag-ledger--fd6--p16/evidence/query-comparison.txt) · [评审](../../../bag-ledger--fd6--p16/REVIEW.md) |

## 验证与边界

本批通过独立验收 16/16 项。探索配额 4 项（要求至少 4 项），需求配额 6 项（要求至少 4 项）。四个探索项目各有三名独立评审，覆盖文献与问题、方法与实现、复现与反例。其余十二项各有独立评审。全批合计 24 项独立评审任务，16 套回归测试合计通过 212 项。P05–P08、P14、P15 按各自立项中的一手工作流证据计入需求配额。使用者访谈、设备实测和真实人声演唱均未开展。P09、P13 已核对音频解码、频率、时长与重渲染。主观听感尚无验收依据。

环境为 Linux CPU、Python 3.12、NumPy、SciPy、FFmpeg 及按需使用的 Chromium、原生 GROMACS 和 Frotz。主智能体和子智能体总并发上限为 7。16 名不同项目负责人分波工作，独立评审实际运行被冻结的版本。交付前的打包审查核对了 189 个 README 相对链接并重建了乐谱和音频，字形维护命令也已补入 P09 文档。主智能体也参与 P01、P02、P11、P12、P14、P15 的深化实现。

[完整测试结果](tests.txt) · [验收清单和文件校验和](manifest.json) · [全部审查与独立脚本](reviews/) · [打包审查](reviews/packaging.md) · [候选及替换理由](discovery/) · [共享登记提交，序号 1106–1121](https://github.com/juglanshutao-sudo/codex-random/commit/f9506288ef86d0514ab3680b252c4c99840b11ef)

在独立检出的仓库根目录运行 `python _lab/batches/20261201-fd6c785e3e/verify.py` 核对文件和评审关系。运行同目录的 `run_tests.py` 可重执行所有项目回归测试，依赖见各项目 README。

[GitHub 交付回执与固定版本](receipt.md)
