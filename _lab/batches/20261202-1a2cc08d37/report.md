# 自主研发实验室 · 20261202-1a2cc08d37

16 项均达到 V3 并通过独立终验，涉及六类作品。其中 4 项为探索研发，4 项为有公开需求证据的实用软件。项目负责人 16 名，独立终审责任 24 项，主智能体及最多 6 名子智能体同时工作。

**先体验**《合队之线》的两手残局，或在《灯下少一色》中拖灯、开门并导出一张剧照。关心数据来历，可从《测站无冻期年历》的方案比较点进一年的原始低温。关心计算结果能否相信，可从《浅拱的折返平衡线》的近峰假根和独立势垒积分入手。

[按类别浏览](index.html) · [全仓作品索引](../../catalog/README.md) · [逐项验收版本及评审人](progress.json)

| 槽位 | 源码与运行 | 类别 | 实际操作与验证所得 | 体验、审查与代码 |
| --- | --- | --- | --- | --- |
| P01 | [岸槛上的静水](../../../sill-balance--1a2cc0--p01/README.md) | 工程与科研 | 在阶槛上分辨伪流与真实弱波。独立新增台阶与迟滞积分一致，另有干湿岸线、参照网格和 HLL 误差对照。 | [体验](../../../sill-balance--1a2cc0--p01/evidence/comparison.png) · [终验](../../../sill-balance--1a2cc0--p01/reviews/acceptance.md) · [版本](https://github.com/juglanshutao-sudo/codex-random/commit/e632b078c27d29e362aa472b6973a2c3efa58421) |
| P02 | [浅拱的折返平衡线](../../../arch-turn--1a2cc0--p02/README.md) | 工程与科研 | 区分近峰平衡分支，并从静力势能计算势垒。55 位独立积分重现约 2.419×10⁻²⁵ 的势垒。 | [体验](../../../arch-turn--1a2cc0--p02/evidence/matrix/rise-0.075/equilibrium.png) · [终验](../../../arch-turn--1a2cc0--p02/reviews/acceptance.md) · [版本](https://github.com/juglanshutao-sudo/codex-random/commit/e632b078c27d29e362aa472b6973a2c3efa58421) |
| P03 | [前缀之外的载波 · Prefix Window](../../../prefix-window--1a2cc0--p03/README.md) | 工程与科研 | 在同一段含噪信号上比较两种均衡器。12,288 对观测和 6,144 条零陷评分独立复算，极小增益时仍能读到有限的 MSE。 | [体验](../../../prefix-window--1a2cc0--p03/evidence/v3/noise-frontier.png) · [终验](../../../prefix-window--1a2cc0--p03/reviews/acceptance.md) · [版本](https://github.com/juglanshutao-sudo/codex-random/commit/b575a44c824bd4681042cb6826f1f29235bd9138) |
| P04 | [曲线移动后的久期](../../../curve-hedge--1a2cc0--p04/README.md) | 工程与科研 | 期限节点以外的冲击可逆转策略排序。冲击区间移动后，关键期限策略误差较大的配对由 48/64 变为 16/64。 | [体验](../../../curve-hedge--1a2cc0--p04/evidence/curve-shifts.png) · [终验](../../../curve-hedge--1a2cc0--p04/reviews/acceptance.md) · [版本](https://github.com/juglanshutao-sudo/codex-random/commit/83cbc8ed3926575655a7626625d36f7067860526) |
| P05 | [河流基流分割台](../../../baseflow-turns--1a2cc0--p05/README.md) | 实用软件 | 按五种相位分割 USGS 日流量。独立复算得到 344 个共同支撑日，孤立支点和洪峰日期可以从图表追查。 | [体验](../../../baseflow-turns--1a2cc0--p05/examples/water-year-2002/hydrograph.svg) · [终验](../../../baseflow-turns--1a2cc0--p05/reviews/acceptance.md) · [版本](https://github.com/juglanshutao-sudo/codex-random/commit/54b75b64dc06dbc1002cec161705e2f35b5ed058) |
| P06 | [乐队变调双谱夹](../../../capo-bandbook--1a2cc0--p06/README.md) | 实用软件 | 从一份 ChordPro 原稿生成实音谱和吉他按法谱。打印验证为 1/1/2 页，独立修改低音、和弦性质或歌词锚点均被发现。 | [体验](../../../capo-bandbook--1a2cc0--p06/demo/rehearsal/rehearsal.html) · [终验](../../../capo-bandbook--1a2cc0--p06/reviews/acceptance.md) · [版本](https://github.com/juglanshutao-sudo/codex-random/commit/e6fff909953b39cd17b9a28eb06aea15f983c107) |
| P07 | [电台通联方格成绩单](../../../grid-confirmed--1a2cc0--p07/README.md) | 实用软件 | 把纸卡、日志和 LoTW 确认交叉核对。官方 ADIF 样本解析出 6,191 条记录，跨文件时间差一秒和重复记录均不会误计分。 | [体验](../../../grid-confirmed--1a2cc0--p07/evidence/reconciled/grids.csv) · [终验](../../../grid-confirmed--1a2cc0--p07/reviews/acceptance.md) · [版本](https://github.com/juglanshutao-sudo/codex-random/commit/54b75b64dc06dbc1002cec161705e2f35b5ed058) |
| P08 | [测站无冻期年历](../../../freeze-window--1a2cc0--p08/README.md) | 实用软件 | 从 NOAA Madison 的 25 年逐日低温对比三个试种方案，分别有 20、6、16 个无冻年份，结果可追到具体站日。 | [体验](../../../freeze-window--1a2cc0--p08/examples/madison-comparison/comparison.html) · [终验](../../../freeze-window--1a2cc0--p08/reviews/acceptance.md) · [版本](https://github.com/juglanshutao-sudo/codex-random/commit/e2e31c24d07878b2a8c05ffd07a535ac672fac2f) |
| P09 | [合队之线 · Gather Lines](../../../gather-lines--1a2cc0--p09/README.md) | 游戏 | 从任意历史局面试走两手，再回到原谱。一个残局的 28 个候选、855 个应手中，3 个候选躲过下一手立即败局。 | [体验](../../../gather-lines--1a2cc0--p09/index.html) · [终验](../../../gather-lines--1a2cc0--p09/reviews/acceptance.md) · [版本](https://github.com/juglanshutao-sudo/codex-random/commit/2eca051cfe0d049e0127704c9c1c30123d89ae3e) |
| P10 | [灯下少一色 · Borrowed Shadows](../../../borrowed-shadows--1a2cc0--p10/README.md) | 视觉交互 | 用三色灯照纸偶、推开亭门、保存剧照。无字盲读辨认出推门，旧照回放的 378,400 个像素全部相符。 | [体验](../../../borrowed-shadows--1a2cc0--p10/index.html) · [终验](../../../borrowed-shadows--1a2cc0--p10/reviews/acceptance.md) · [版本](https://github.com/juglanshutao-sudo/codex-random/commit/48a2d0ec0c65ec09af4caf8c5d4290753597b3e4) |
| P11 | [针尖断句 · Needle Phrases](../../../needle-phrases--1a2cc0--p11/README.md) | 创作工具 | 移动十六分音符转向点，试听并导出搓盘短句。示范的首个转向推迟 5,000 帧，其后 60,000 帧保持一致。 | [体验](../../../needle-phrases--1a2cc0--p11/index.html) · [终验](../../../needle-phrases--1a2cc0--p11/reviews/acceptance.md) · [版本](https://github.com/juglanshutao-sudo/codex-random/commit/b575a44c824bd4681042cb6826f1f29235bd9138) |
| P12 | [四次开窗的信 · Quarterturn Letter](../../../quarterturn-letter--1a2cc0--p12/README.md) | 创作工具 | 把四段文字排入可旋转的纸窗，打印校样逐孔比对。四个方向的 36 个孔位、读序、纸上坐标和字形均已独立核准。 | [体验](../../../quarterturn-letter--1a2cc0--p12/index.html) · [终验](../../../quarterturn-letter--1a2cc0--p12/reviews/acceptance.md) · [版本](https://github.com/juglanshutao-sudo/codex-random/commit/93274fe3413b5b4dd4f26c0bd3232d2f8088f955) |
| P13 | [方程分块 · Equation Blocks](../../../equation-blocks--1a2cc0--p13/README.md) | 基础系统 | 从稀疏矩阵定位局部结构缺额。NIST 案例的 400 个位置与 SciPy 一致，48 对匹配均落在实际非零位置。 | [体验](../../../equation-blocks--1a2cc0--p13/evidence/demo.txt) · [终验](../../../equation-blocks--1a2cc0--p13/reviews/acceptance.md) · [版本](https://github.com/juglanshutao-sudo/codex-random/commit/6d09ac8927017da34c2770563e74b3ad1834c74d) |
| P14 | [宏的出生地 · Scope Spindle](../../../scope-spindle--1a2cc0--p14/README.md) | 基础系统 | 按源代码行列追查宏展开，能区分相同绑定经不同宏定义抵达的两条路径。嵌套运算溢出也保留调用位置。 | [体验](../../../scope-spindle--1a2cc0--p14/evidence/v3-routes.txt) · [终验](../../../scope-spindle--1a2cc0--p14/reviews/acceptance.md) · [版本](https://github.com/juglanshutao-sudo/codex-random/commit/6d09ac8927017da34c2770563e74b3ad1834c74d) |
| P15 | [采样还原式 · Probe Polynomial](../../../probe-polynomial--1a2cc0--p15/README.md) | 基础系统 | 用有限域观测恢复稀疏多项式，再由接收方独立核验证书。254 个独立证书通过，七类篡改能被定位。 | [体验](../../../probe-polynomial--1a2cc0--p15/evidence/v1/reading.txt) · [终验](../../../probe-polynomial--1a2cc0--p15/reviews/acceptance.md) · [版本](https://github.com/juglanshutao-sudo/codex-random/commit/d9ea19bd6500c09612178fce8c1c2724fc794361) |
| P16 | [双时钟渡口 · Gray Ferry](../../../gray-ferry--1a2cc0--p16/README.md) | 基础系统 | 逐时钟沿检验异步 FIFO 数据顺序。深度 2、4 的状态闭合；独立搜索确认错址变体的最短反例为 13 个时刻。 | [体验](../../../gray-ferry--1a2cc0--p16/evidence/harbor.txt) · [终验](../../../gray-ferry--1a2cc0--p16/reviews/acceptance.md) · [版本](https://github.com/juglanshutao-sudo/codex-random/commit/83cbc8ed3926575655a7626625d36f7067860526) |

## 打开展示与复现

在仓库根执行 `python -m http.server 8000 --bind 127.0.0.1`，浏览器打开 `http://127.0.0.1:8000/_lab/batches/20261202-1a2cc08d37/index.html`。表中链接也可直接浏览文档、研究图、PDF、音频和项目源码。网页应用从本地服务器可直接操作。

在各项目 README 查看安装依赖。综合验收以 Linux、Python 3.12、Node 24、Chromium 156、Icarus Verilog 12 执行，使用 NumPy、SciPy、Matplotlib、Playwright、Pillow 与项目注明的 PDF 工具。已安装依赖后，在本目录运行 `python -B replay.py`，亦可指定槽位如 `python -B replay.py P03 P08`。按项目复制到临时目录后逐条执行，结果见[本次完整输出](replay.txt)。

## 需求、边界与归属

四项实用软件的需求分别来自 [USGS 日流量分析](../../../baseflow-turns--1a2cc0--p05/evidence/references.md)、[ChordPro 变调及分谱工作](../../../capo-bandbook--1a2cc0--p06/evidence/references.md)、[ARRL/LoTW 通联确认](../../../grid-confirmed--1a2cc0--p07/research/references.md)、[NOAA 冻结风险统计](../../../freeze-window--1a2cc0--p08/evidence/references.md)。所有项目的参照作品、采用与改进点见[选题记录](selection.json)及各自 README。探索项目的结论限于其登记条件，原始负结果与终审反例均可回读。

每项的验收页记载独立复验人及具体边界。纸样核到实际 PDF，搓盘核到回放和导出 PCM，FIFO 核到数字模型与 RTL；实体裁切、人耳盲听、物理器件测试均未进行。

批次编号按远端登记生成。共同入口接纳序号 1849–1864，选题交易采用正常快进更新。研发、送审与交付记录均在各项目目录和本目录。[登记事务](https://github.com/juglanshutao-sudo/codex-random/commit/7c4a94f07264b10404333b11b5fcc7541e88faff) · [16 个登记路径](registration.json) · [并发、设计与环境](brief.md)

## 远端保存回执

成果与完整公共索引已合入 [main 的交付提交 647cc7ae](https://github.com/juglanshutao-sudo/codex-random/commit/647cc7ae67bb8da1e9e4c4b55a212e879f56e3a1)。当次索引含 1,327 项，保留了此前全部 1,311 项。本批分支回读核对了 773 个文件对象，main 回读另含两份公共索引，共 775 个。比较使用分支实际获取的提交、祖先关系、文件路径、模式及对象 ID。

[共同登记关闭提交 7e984465](https://github.com/juglanshutao-sudo/codex-random/commit/7e984465ef5aa722e1dc3877d45d1efdc2f38754) 保存了 16 条完成记录。逐条远端回读核对了 completed 状态、各自的唯一负责人及对应的交付版本。交付前另独立检查了展示页全部 19 个作品链接，以及 16 份终验页的全部 72 个本地链接。
