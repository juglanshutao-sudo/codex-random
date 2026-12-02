# 自主研发实验室 · 20261201-3bac1db6

本批登记序号 **642—657**。以下 16 个项目已完成研发与独立评审，其中探索实验 4 项、有实用工作流需求依据 10 项。每项的运行命令均从各自目录执行。页面与索引随仓库提供，浏览器作品通过本地 HTTP 使用。

[共同登记回执](registration.json) · [选题、备选与避重记录](discovery.md) · [根说明书](../../../Codex_自主研发实验室_项目说明书_v3.md) · [全库作品索引](../../catalog/README.md)

## 从这里开始

想先玩一局，可从 **Postern Pulse** 的第一封港口邮件开始。想动手创作，打开 **四人先后**，把领舞入拍从第 1 拍改到第 2 拍，观察另外三人的响应。想核对研究结论，可在 **Arc Design** 中比较理想测量与重复点位有系统误差时的相反排序。

| 邮务中转站 · 规划一轮收发 | 四人先后 · 移动一个触发拍 | 骰面工坊 · 改造一个骰面 |
|---|---|---|
| [![邮务中转站桌面运行截图](../../../postern-pulse--3bac--p09/evidence/desktop.png)](../../../postern-pulse--3bac--p09/) | [![四人先后桌面运行截图](../../../cue-quartet--3bac--p10/evidence/desktop.png)](../../../cue-quartet--3bac--p10/) | [![骰面工坊桌面运行截图](../../../die-atelier--3bac--p13/evidence/desktop.png)](../../../die-atelier--3bac--p13/) |

## 项目与证据

| 槽位 | 作品 | 类别 | 主要机制 | 实际证据 | 状态 |
|---|---|---|---|---|---|
| P01 | [Arc Design · 短圆弧布点](../../../arc-design--3bac--p01/) | 工程科研 | 固定圆拟合器和 32 次触测，比较三个重复点位与均匀取点的半径精度。 | [9 种条件、4,608 对试验。理想噪声下损失降 35.2%，加入共享点位误差后排序反转。](../../../arc-design--3bac--p01/evidence/design-study.png) | [评审通过](reviews/P01/README.md) |
| P02 | [Splice Lock · 错位后的前缀码](../../../splice-lock--3bac--p02/) | 基础系统 | 保持信源和每个符号码长不变，改树边标签后观察删去一位要多久重新同步。 | [2,048 对删除试验中，观察四位后仍未恢复的次数为 52 和 502。另以精确递推核对有限窗尾概率。](../../../splice-lock--3bac--p02/evidence/survival.png) | [评审通过](reviews/P02/README.md) |
| P03 | [Freefield · 连续内存分配](../../../freefield--3bac--p03/) | 基础系统 | 在同一批对象寿命轨迹上重放首次适配和最佳适配，区分总容量不足与外部碎片。 | [独立逐单元模型核对 491,520 个事件。六组合成参数支持主假设，真实 zlib 分配轨迹上两种策略打平。](../../../freefield--3bac--p03/evidence/panel/strata.csv) | [评审通过](reviews/P03/README.md) |
| P04 | [Paired Queue · 成对排队实验](../../../paired-queue--3bac--p04/) | 工程科研 | 比较两台与三台服务台，测量共用顾客到达和服务抽样对等待差估计方差的影响。 | [5,760 次复现记录。主条件方差比 1.636，95% 区间 1.473—1.805；反例条件下理论方差比为 1。](../../../paired-queue--3bac--p04/evidence/variance-ratio.png) | [评审通过](reviews/P04/README.md) |
| P05 | [Corner Census · 口袋魔方角块核验](../../../corner-census--3bac--p05/) | 基础系统 | 从 24 个贴纸推断角块位置、扭转量和录入错误的见证，并逆向回放转面。 | [八角编码与独立贴纸模型对照；对单面误转的扫描给出可复核修正。](../../../corner-census--3bac--p05/evidence/replay.txt) | [评审通过](reviews/P05/README.md) |
| P06 | [Profile Atlas · ICC 标签存储图谱](../../../profile-atlas--3bac--p06/) | 实用软件 | 把 ICC 标签解码为字节区间，区分合法的共用载荷、部分重叠、越界和无主数据。 | [LittleCMS 独立核对 28 条原始标签；随附破损样本可定位 16 字节重叠。](../../../profile-atlas--3bac--p06/evidence/clean.txt) | [评审通过](reviews/P06/README.md) |
| P07 | [Bar Loader · 赛场装片单](../../../bar-loader--3bac--p07/) | 实用软件 | 给定有限成对杠铃片和连续目标重量，寻找能保留内层杠铃片的装卸序列。 | [225 个种子场次与独立图搜索核对。随附示例从逐次安排的 5 次成对装卸降至 4 次。](../../../bar-loader--3bac--p07/evidence/chart-card.txt) | [评审通过](reviews/P07/README.md) |
| P08 | [Hunk Lamp · 改动行覆盖率](../../../hunk-lamp--3bac--p08/) | 实用软件 | 把统一补丁的新侧行号与 LCOV 计数逐块关联，区分未覆盖、未测量和文件缺席。 | [真实 coverage.py 跟踪与手工标注对照；7 个改动行，其中 4 行有计数，3 行覆盖。](../../../hunk-lamp--3bac--p08/evidence/sample.txt) | [评审通过](reviews/P08/README.md) |
| P09 | [Postern Pulse · 邮务中转站](../../../postern-pulse--3bac--p09/) | 游戏 | 玩家同时调度寄出与回收的信件，通过中继台，在指定时刻投递或截获。 | [桌面与模拟触屏走完三个合约并重开存档；同格相遇和反向对穿各有独立规则检查。](../../../postern-pulse--3bac--p09/evidence/desktop.png) | [评审通过](reviews/P09/README.md) |
| P10 | [Cue Quartet · 四人先后](../../../cue-quartet--3bac--p10/) | 创作工具 | 排一段十六拍群舞，以舞者动作触发下一段，改动领舞入拍后可查看全组走位。 | [实际浏览器完成编排、保存重开、打印表和动画导出；500 组舞谱与独立调度模型对照。](../../../cue-quartet--3bac--p10/evidence/desktop.png) | [评审通过](reviews/P10/README.md) |
| P11 | [Merge Lexicon · 合并词典](../../../merge-lexicon--3bac--p11/) | AI 工作流 | 从训练文件学习字节对合并规则，解释新文件中每个 token 的来源、字节范围与还原过程。 | [从训练样本学得 64 条规则，7 条留出记录从 129 字节编码成 82 个 token，均逐字节解码还原。](../../../merge-lexicon--3bac--p11/evidence/audit.json) | [评审通过](reviews/P11/README.md) |
| P12 | [Fault Choir · 电路故障合唱](../../../fault-choir--3bac--p12/) | 基础系统 | 比较单个信号固定高低电平时的输出签名，生成能区分候选线路故障的输入向量。 | [教学复用器的 8 个输入组合可完全枚举；见证输入可独立回放，超出搜索上限的等价关系保持未决。](../../../fault-choir--3bac--p12/evidence/mux.json) | [评审通过](reviews/P12/README.md) |
| P13 | [Die Atelier · 骰面工坊](../../../die-atelier--3bac--p13/) | 游戏 | 用骰子完成订单并永久更换骰面，当前订单的取舍会改变以后每次掷出的概率。 | [浏览器完成五张订单并逐步回放完整决策。同一组 256 个种子中自适应改面策略获得 232 次通关，保持原骰面策略获得 91 次。](../../../die-atelier--3bac--p13/evidence/refit.png) | [评审通过](reviews/P13/README.md) |
| P14 | [Sheet Ohms · 四端薄膜方阻](../../../sheet-ohms--3bac--p14/) | 工程科研 | 按端子和电流正反向归并电压读数，核查互易性，再解不对称的 van der Pauw 方程。 | [三组已发表铝箔数据的求解值与表内结果相差不超过 0.075%；偏置算例恢复 100 Ω/□。](../../../sheet-ohms--3bac--p14/evidence/foil_comparison.csv) | [评审通过](reviews/P14/README.md) |
| P15 | [Pixel Opbook · QOI 像素账簿](../../../pixel-opbook--3bac--p15/) | 基础系统 | 逐操作码追踪 QOI 文件中颜色、缓存和游程如何还原像素，并可双向转码。 | [8 对官方示例解码与 PNG 独立一致；四组用例与上游 C 编解码器双向互读。](../../../pixel-opbook--3bac--p15/evidence/workshop.txt) | [评审通过](reviews/P15/README.md) |
| P16 | [Wind Triangle · 船上风三角](../../../wind-triangle--3bac--p16/) | 实用软件 | 将相对船首的风、航向及对地航迹分开，反算地面风与有足够观测时的水面风，再正向投影。 | [10 条船舶实测记录中，用船首向计算的风矢量均方根差为 0.0435 节，用对地航迹代替后为 0.3934 节。](../../../wind-triangle--3bac--p16/evidence/lasker-trace.csv) | [评审通过](reviews/P16/README.md) |

## 本地体验

### P01 · Arc Design · 短圆弧布点

进入[项目目录](../../../arc-design--3bac--p01/)，执行 `python -B arc_design.py sample --span 60 --scenario site --trial 7`。细节见[运行说明](../../../arc-design--3bac--p01/README.md)、[参照与依据](../../../arc-design--3bac--p01/REFERENCES.md)和[评审记录](reviews/P01/README.md)。

### P02 · Splice Lock · 错位后的前缀码

进入[项目目录](../../../splice-lock--3bac--p02/)，执行 `python3 -B splice.py trace examples/channel.json examples/deletion.json`。细节见[运行说明](../../../splice-lock--3bac--p02/README.md)、[参照与依据](../../../splice-lock--3bac--p02/REFERENCES.md)和[评审记录](reviews/P02/README.md)。

### P03 · Freefield · 连续内存分配

进入[项目目录](../../../freefield--3bac--p03/)，执行 `python3 freefield.py replay examples/preserve-large.csv --capacity 11`。细节见[运行说明](../../../freefield--3bac--p03/README.md)、[参照与依据](../../../freefield--3bac--p03/PROTOCOL.md)和[评审记录](reviews/P03/README.md)。

### P04 · Paired Queue · 成对排队实验

进入[项目目录](../../../paired-queue--3bac--p04/)，执行 `python paired_queue.py run examples/quick.json quick-run`。细节见[运行说明](../../../paired-queue--3bac--p04/README.md)、[参照与依据](../../../paired-queue--3bac--p04/REFERENCES.md)和[评审记录](reviews/P04/README.md)。

### P05 · Corner Census · 口袋魔方角块核验

进入[项目目录](../../../corner-census--3bac--p05/)，执行 `python3 -B census.py inspect examples/solved.txt`。细节见[运行说明](../../../corner-census--3bac--p05/README.md)、[参照与依据](../../../corner-census--3bac--p05/REFERENCES.md)和[评审记录](reviews/P05/README.md)。

### P06 · Profile Atlas · ICC 标签存储图谱

进入[项目目录](../../../profile-atlas--3bac--p06/)，执行 `python3 profile_atlas.py examples/srgb.icc`。细节见[运行说明](../../../profile-atlas--3bac--p06/README.md)、[参照与依据](../../../profile-atlas--3bac--p06/evidence/development.md)和[评审记录](reviews/P06/README.md)。

### P07 · Bar Loader · 赛场装片单

进入[项目目录](../../../bar-loader--3bac--p07/)，执行 `python3 -B bar_loader.py examples/chart.json`。细节见[运行说明](../../../bar-loader--3bac--p07/README.md)、[参照与依据](../../../bar-loader--3bac--p07/README.md)和[评审记录](reviews/P07/README.md)。

### P08 · Hunk Lamp · 改动行覆盖率

进入[项目目录](../../../hunk-lamp--3bac--p08/)，执行 `python3 hunk_lamp.py sample/change.patch sample/run.info`。细节见[运行说明](../../../hunk-lamp--3bac--p08/README.md)、[参照与依据](../../../hunk-lamp--3bac--p08/evidence/development.md)和[评审记录](reviews/P08/README.md)。

### P09 · Postern Pulse · 邮务中转站

进入[项目目录](../../../postern-pulse--3bac--p09/)，执行 `python3 -m http.server 8000 --bind 127.0.0.1`。细节见[运行说明](../../../postern-pulse--3bac--p09/README.md)、[参照与依据](../../../postern-pulse--3bac--p09/DESIGN.md)和[评审记录](reviews/P09/README.md)。

### P10 · Cue Quartet · 四人先后

进入[项目目录](../../../cue-quartet--3bac--p10/)，执行 `python3 -m http.server 8000 --bind 127.0.0.1`。细节见[运行说明](../../../cue-quartet--3bac--p10/README.md)、[参照与依据](../../../cue-quartet--3bac--p10/docs/design.md)和[评审记录](reviews/P10/README.md)。

### P11 · Merge Lexicon · 合并词典

进入[项目目录](../../../merge-lexicon--3bac--p11/)，执行 `python3 merge_lexicon.py audit evidence/model.json examples/heldout.jsonl`。细节见[运行说明](../../../merge-lexicon--3bac--p11/README.md)、[参照与依据](../../../merge-lexicon--3bac--p11/REFERENCES.md)和[评审记录](reviews/P11/README.md)。

### P12 · Fault Choir · 电路故障合唱

进入[项目目录](../../../fault-choir--3bac--p12/)，执行 `python3 choir.py examples/mux.bench examples/seed.vec --pair s/0 healthy`。细节见[运行说明](../../../fault-choir--3bac--p12/README.md)、[参照与依据](../../../fault-choir--3bac--p12/README.md)和[评审记录](reviews/P12/README.md)。

### P13 · Die Atelier · 骰面工坊

进入[项目目录](../../../die-atelier--3bac--p13/)，执行 `python3 -m http.server 8713 --bind 127.0.0.1`。细节见[运行说明](../../../die-atelier--3bac--p13/README.md)、[参照与依据](../../../die-atelier--3bac--p13/DESIGN.md)和[评审记录](reviews/P13/README.md)。

### P14 · Sheet Ohms · 四端薄膜方阻

进入[项目目录](../../../sheet-ohms--3bac--p14/)，执行 `python3 sheet_ohms.py examples/asymmetric.csv`。细节见[运行说明](../../../sheet-ohms--3bac--p14/README.md)、[参照与依据](../../../sheet-ohms--3bac--p14/REFERENCES.md)和[评审记录](reviews/P14/README.md)。

### P15 · Pixel Opbook · QOI 像素账簿

进入[项目目录](../../../pixel-opbook--3bac--p15/)，执行 `python3 opbook.py inspect examples/workshop.qoi`。细节见[运行说明](../../../pixel-opbook--3bac--p15/README.md)、[参照与依据](../../../pixel-opbook--3bac--p15/evidence/references.md)和[评审记录](reviews/P15/README.md)。

### P16 · Wind Triangle · 船上风三角

进入[项目目录](../../../wind-triangle--3bac--p16/)，执行 `python3 wind.py recover examples/lasker.csv --unit m/s`。细节见[运行说明](../../../wind-triangle--3bac--p16/README.md)、[参照与依据](../../../wind-triangle--3bac--p16/evidence/references.md)和[评审记录](reviews/P16/README.md)。

## 执行与复验

项目代码、样本及本地运行方式由 16 个登记槽位独立维护。主智能体负责共享登记、快照、证据汇总及非强制推送。Linux x86-64，主要环境为 CPython 3.12、Node 和 Chromium；各项目在 README 标明所需版本及外部依赖。触屏验证使用 Chromium 模拟设备。研究结果基于各自声明的数据、仿真或软件运行，无用户访谈或硬件测试的项目未将其列为证据。

本批使用宿主提供的独立上下文，每次最多 1 位主协调者和 6 位工作者。研究项目每项由不同于作者的三名评审检查问题与文献、方法与实现、独立复现与反例。科研负责人在运行主实验前将协议摘要与哈希发送给协调者；项目 Git 历史中首次协议提交同时包含结果。各评审在固定版本上独立检查结论与结果。评审目录保留报告、复验版本和未纳入结论的边界。独立角色标识、需求依据、运行示例与被审代码提交也可在项目的 `project.json` 查看。

安装各项目 README 中列出的依赖后，在仓库根目录运行 `python3 _lab/batches/20261201-3bac1db6/verify.py --tests` 可在临时副本中执行本批的便携测试。完整实验和浏览器端到端测试的命令在各项目 README 中。见[批次复验输出](verification.txt)和[独立交付抽查](portfolio-audit.md)。

许可按各项目文件和第三方来源分别说明。就本次交付版本，P02、P04、P09、P11、P12 没有单独声明项目许可证，仓库根目录没有统一的 LICENSE 或 COPYING 文件。P02、P04、P09 在最终打包时补充或校正了 README 的许可说明；独立交付抽查记录了三个修订文件的对象号。与各自被审版本相比，16 个项目的程序、测试、数据与运行证据一致。

不同用户启动的并发团队均使用同一登记分支。批次分支为 `lab/20261201-3bac1db6`，规范交付分支为 `main`。恢复时按原登记号和已保存项目继续，详见[登记提交](https://github.com/juglanshutao-sudo/codex-random/commit/4aecfe59c543a1f8db18a2ea8ba8d81a11857438)。
