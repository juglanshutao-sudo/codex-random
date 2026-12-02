# 自主研发实验室 · 20261201-a77c75db

本批次 16 项完成。4 项探索研究分别由三名独立评审检查已有工作、方法与实现、复现与反例。需求配额采用 8 项，覆盖字幕制作、声场换序、旧图迁移、棋谱备课、书口印样、汇编跳距、表格重算及分类反事实。每项的来源、查阅日期和具体工作情境见对应项目的 project.json。

## 先体验哪一项

- **想动手制作**，从[书口暗画工房](../../../projects/edge-folio--a77c75db--p12/)开始。翻扇书口，错换第 4、5 叶，观察两个方向的图案，再导出可裁切的印样。
- **想玩一局**，打开[最后三墩](../../../projects/last-trick--a77c75db--p10/)。打完残局后可回到第一次丢墩前重选，比较有将和无将的路线。
- **想做可反驳的实验**，试试[重绘面积实验](../../../projects/damage-atlas--a77c75db--p01/)。四个像素就能让贪心方案输给精确分组，统计实验同时表明，大差距出现的频率低于预设门槛。
- **想直接听作品**，下载[铅笔四重奏的无损录音](../../../projects/graphite-quartet--a77c75db--p16/media/graphite-quartet.flac)，对照动作总谱听四支笔何时离纸、何时叠奏。

## 项目与交付

项目名进入源码与运行说明。四个网页项目从各自目录启动静态服务器。GitHub 上的 HTML 链接显示源文件。其他项目提供命令行、可播放的录音、图表或可重建的文件。

|槽位与类别|项目|实际体验与验证结果|状态与证据|
|---|---|---|---|
|P01 · 工程与科研|[重绘面积实验](../../../projects/damage-atlas--a77c75db--p01/)|四点反例的贪心成本为 79，精确分组为 68。主实验只有 7/320 个条件相差至少 5%，低于预设的 32 个，主假设被反驳。|已完成 · [成品](../../../projects/damage-atlas--a77c75db--p01/evidence/damage-atlas.png) · [评审](../../../projects/damage-atlas--a77c75db--p01/reviews/) · [验收](acceptance/P01.json)|
|P02 · 工程与科研|[热场罗盘](../../../projects/heat-compass--a77c75db--p02/)|等波长的 (5,0) 与 (4,3) 各自调谐时实测收敛阶为 4.0066、4.0035，交换比例降到约二阶。两方向混合场也回到二阶。|已完成 · [成品](../../../projects/heat-compass--a77c75db--p02/results/heat-compass.png) · [评审](../../../projects/heat-compass--a77c75db--p02/reviews/) · [验收](acceptance/P02.json)|
|P03 · 工程与科研|[正反读数台](../../../projects/drift-chopper--a77c75db--p03/)|末次读数迟到 1 秒时，时间校正把线性偏差从 0.25 µV 降到零，噪声方差由 0.25000 升到 0.25735 µV²。9 个条件下的 27 个方法结果均通过预设检验。|已完成 · [成品](../../../projects/drift-chopper--a77c75db--p03/evidence/timing-sweep.svg) · [评审](../../../projects/drift-chopper--a77c75db--p03/reviews/) · [验收](acceptance/P03.json)|
|P04 · 工程与科研|[下一抽的未知量](../../../projects/unseen-mass--a77c75db--p04/)|四种 256 类总体共运行 8,192 次，40 项预设判据通过。块长 4 的八个主条件中，按块计数修复了逐行单现数归零造成的误差。|已完成 · [成品](../../../projects/unseen-mass--a77c75db--p04/evidence/errors.png) · [评审](../../../projects/unseen-mass--a77c75db--p04/reviews/) · [验收](acceptance/P04.json)|
|P05 · 实用独立软件|[字幕时码校样](../../../projects/cue-proof--a77c75db--p05/)|第 9、13 行修复后得到与正确原稿逐字节相同的 203 字节，二次计划为零项。正常双声叠置可按单轨交付要求单独提示。|已完成 · [成品](../../../projects/cue-proof--a77c75db--p05/examples/two-speakers.vtt) · [评审](../../../projects/cue-proof--a77c75db--p05/reviews/) · [验收](acceptance/P05.json)|
|P06 · 实用独立软件|[声场换序台](../../../projects/ambi-order--a77c75db--p06/)|四轨换序并量化 W 增益，独立解码示例 144,000 个采样无差异。两向各穷举 65,536 个 16 位 W 码位，首次转换均吻合十进制参照。|已完成 · [成品](../../../projects/ambi-order--a77c75db--p06/examples/linecheck-ambix.wav) · [评审](../../../projects/ambi-order--a77c75db--p06/reviews/) · [验收](acceptance/P06.json)|
|P07 · 实用独立软件|[旧图逐点校样](../../../projects/ham-lantern--a77c75db--p07/)|分别追出 RGB 最后写入的像素及平面行。原创图与 FFmpeg 对照 60,216 个 RGB 字节，Aminet 历史图对照 491,520 字节，全部相符。|已完成 · [成品](../../../projects/ham-lantern--a77c75db--p07/examples/harbor.png) · [评审](../../../projects/ham-lantern--a77c75db--p07/reviews/) · [验收](acceptance/P07.json)|
|P08 · 实用独立软件|[棋谱变例拆页](../../../projects/variation-press--a77c75db--p08/)|三份自编棋谱导出 9 份题面与配对解答和索引，共 19 文件。36 局固定种子棋谱的 216 条变例均可回到原树并重放。|已完成 · [成品](../../../projects/variation-press--a77c75db--p08/examples/book/index.json) · [评审](../../../projects/variation-press--a77c75db--p08/reviews/) · [验收](acceptance/P08.json)|
|P09 · 完整游戏|[冰壶末局](../../../projects/button-ice--a77c75db--p09/)|玩家瞄准并选力、旋向，电脑用同一物理模型选靠营或击打。桌面、手机均实打两局共 12 投，逐投回放得到各自的原比分。|已完成 · [成品](../../../projects/button-ice--a77c75db--p09/index.html) · [评审](../../../projects/button-ice--a77c75db--p09/reviews/) · [验收](acceptance/P09.json)|
|P10 · 完整游戏|[最后三墩](../../../projects/last-trick--a77c75db--p10/)|六道四家明牌桥牌残局，可定位首次失墩并从此前缀重打。独立穷举核对 540 个牌局状态、693 个合法着分值；有将及无将各完成成、败两条路线。|已完成 · [成品](../../../projects/last-trick--a77c75db--p10/index.html) · [评审](../../../projects/last-trick--a77c75db--p10/reviews/) · [验收](acceptance/P10.json)|
|P11 · 视觉与交互作品|[摆写信笺](../../../projects/pendulum-letters--a77c75db--p11/)|调整两个阻尼摆、十二段抬落笔和三版相位套印，可保存谱本、复演并导出 3000×2100 明信片。实测带制表符的旧题名迁移后保留频率与笔段。|已完成 · [成品](../../../projects/pendulum-letters--a77c75db--p11/index.html) · [评审](../../../projects/pendulum-letters--a77c75db--p11/reviews/) · [验收](acceptance/P11.json)|
|P12 · 创作工具|[书口暗画工房](../../../projects/edge-folio--a77c75db--p12/)|双图拆成 36 叶纸带，可试错装、下载纸样并反向重组。双面 714,240 像素逐点相同，四页 A4 PDF 抽验 128 个色点，最大单通道差 5/255。|已完成 · [成品](../../../projects/edge-folio--a77c75db--p12/index.html) · [评审](../../../projects/edge-folio--a77c75db--p12/reviews/) · [验收](acceptance/P12.json)|
|P13 · 基础系统|[跳距铸字机](../../../projects/jump-foundry--a77c75db--p13/)|汇编器逐轮加宽越界跳转，产出可重开的字节码。256 个程序共比较 10,240 种布局，两种编码分别核对了 2,699 个执行步骤。|已完成 · [成品](../../../projects/jump-foundry--a77c75db--p13/evidence/cascade.txt) · [评审](../../../projects/jump-foundry--a77c75db--p13/reviews/) · [验收](acceptance/P13.json)|
|P14 · 基础系统|[改算纸](../../../projects/branch-sheet--a77c75db--p14/)|IF 只跟踪实际读取的引用，切换后精确重算。64 个种子的 4,864 份增量／全量快照零差异；1,202 格样表中修改非活动报价只重算 1 格。|已完成 · [成品](../../../projects/branch-sheet--a77c75db--p14/evidence/demo.txt) · [评审](../../../projects/branch-sheet--a77c75db--p14/reviews/) · [验收](acceptance/P14.json)|
|P15 · AI 工作流|[酒样分类边界簿](../../../projects/cellar-margin--a77c75db--p15/)|Wine 固定留出集命中 45/45。1,350 组可动特征约束中，909 组找到重预测命中的候选、441 组不可达。第 26 行只越过成对边界时会落入第三类。|已完成 · [成品](../../../projects/cellar-margin--a77c75db--p15/evidence/row26.json) · [评审](../../../projects/cellar-margin--a77c75db--p15/reviews/) · [验收](acceptance/P15.json)|
|P16 · 视觉与交互作品|[铅笔四重奏](../../../projects/graphite-quartet--a77c75db--p16/)|沿 72 道原创笔迹合成 60 秒立体声四章作品，可循动作总谱定位各声部。发行母带冷渲染逐样本一致，12.27 秒全员离纸期间双声道全零。|已完成 · [成品](../../../projects/graphite-quartet--a77c75db--p16/media/graphite-quartet.flac) · [评审](../../../projects/graphite-quartet--a77c75db--p16/reviews/) · [验收](acceptance/P16.json)|

## 登记、独立性与复现

共同登记事务 [13ce8dd7](https://github.com/juglanshutao-sudo/codex-random/commit/13ce8dd7f113e12b36bb5dc7ae630baf314104aa) 占用序号 561–576，保存工作分支为 `lab/20261201-a77c75db`。登记前对照仓库历史和同期记录，放弃了发生机制冲突的候选；实际接纳的 16 项见[立项与避重记录](selection.md)。研发由 /root/p01 至 /root/p16 分别负责。主智能体占用一个槽位，最多同时有六个子智能体，按完成、复验、修订的先后释放槽位。

独立研究组的三名评审是 research_sources、research_method 和 research_reproduce。四个工具由 media_tools_review 检查，四个界面由 visual 先观察真实截图、再操作桌面及手机。systems_review 检查两个基础系统和分类工作流，sound_review 检查音乐作品。桥牌开发阶段的辅助核算没有计入独立评审。所有评审可以从各项目审查页追溯到当时的源码版本。

集成验收对每个项目分别运行 git archive，在空目录执行共 74 条命令，记录产物、关键输出与退出状态。主要环境为 Linux x86-64、CPython 3.12.14、Node.js 24、Chromium 156、Playwright 1.62、FFmpeg 7.1，以及各研究项目声明的数值依赖。按项目复跑时，从仓库根执行，例如：

```sh
python _lab/batches/20261201-a77c75db/acceptance.py --repo . --rev cadaafe2c6bea50d83a746f4b2c674c341ab4608 --out /tmp/a77c75db-replay P01 P02
```

[全部验收原始记录](acceptance/) · [各项目预研](feasibility/) · [仓库总索引](../../catalog/README.md) · [远端登记与逐项交付回执](https://github.com/juglanshutao-sudo/codex-random/tree/lab/coordination/registry/20261201-a77c75db)

## 验证边界

热场实验的早期提交保存了标量预测，数值接受窗全文在主实验后才进入 Git。书口印样完成浏览器打印、PDF 栅格抽查与数字重组，尚未在纸上打印和装订。音乐完成了逐样本重渲染、瞬态、频谱和静默检查，本批没有人类听辨记录。酒样工具求模型内的可达类别，候选可能越出训练数据范围，不能据此推断酿造过程的因果关系。
