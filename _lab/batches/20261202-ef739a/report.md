# 自主研发实验室 · 20261202-ef739a

本批次交付 16 个独立项目。P01–P04 为探索实验，P05、P06、P08、P09 为四项单独核实需求依据的实用软件。P16 在真实井数据上训练分类器。每个目录都包含可独立运行的实现、使用说明、输入样例或示范和验证材料。界面项目可下载项目目录后在本机启动。代码保存在批次分支并已合入 main。[远端回执](receipt.md)

推荐先体验《山坡围虎》的第五次跳吃残局，然后在《摩尔纹对版》移动叠层、停帧并重开印版。喜欢算法的读者可以从《货架余量》同时给出的 FFD 与 BFD 胜例开始。

| 槽位 | 作品与源码 | 类别 | 验收 | 核心体验与结果 | 入口 |
|---|---|---|---|---|---|
| P01 | [最长公共子序列的性能交叉点](../../../scar-front--ef739a--p01/) | 工程科研 | 通过 | 同样长的两串，何时稀疏匹配输给位并行？交叉区间可用真实计时逐项复核。 | [体验](../../../scar-front--ef739a--p01/evidence/v3/summary.json) · [证据](../../../scar-front--ef739a--p01/evidence/supplement-checks.txt) · [评审](reviews/P01/) |
| P02 | [反转排列能省下多少投票权样本？](../../../pivotal-deal--ef739a--p02/) | 工程科研 | 通过 | 同一套选民，仅改变门槛就可能让反序采样从降低误差变成放大误差。 | [体验](../../../pivotal-deal--ef739a--p02/evidence/quota-paper.csv) · [证据](../../../pivotal-deal--ef739a--p02/evidence/paper-validation.txt) · [评审](reviews/P02/) |
| P03 | [根的敏感边界](../../../root-bracket--ef739a--p03/) | 工程科研 | 通过 | 看到幂基微扰何时令两个实根相撞，并区分端点排序与沿路径的根身份。 | [体验](../../../root-bracket--ef739a--p03/examples/nearby-events.json) · [证据](../../../root-bracket--ef739a--p03/evidence/nearby-events.txt) · [评审](reviews/P03/) |
| P04 | [货架余量](../../../shelf-pressure--ef739a--p04/) | 工程科研 | 通过 | 两种降序装箱法各有胜例，装箱证书和剪枝消融揭示了差距发生在哪一步。 | [体验](../../../shelf-pressure--ef739a--p04/examples/ffd_wins.json) · [证据](../../../shelf-pressure--ef739a--p04/evidence/followup/ablation.json) · [评审](reviews/P04/) |
| P05 | [回行](../../../caption-clock--ef739a--p05/) | 实用独立软件 | 通过 | 为滚屏重复和真实重说保留逐行来源，允许编辑者把有歧义的决定保存并重放。 | [体验](../../../caption-clock--ef739a--p05/examples/harbor.srt) · [证据](../../../caption-clock--ef739a--p05/evidence/editor-run.json) · [评审](reviews/P05/) |
| P06 | [启动包硬链接清单](../../../tar-members--ef739a--p06/) | 实用独立软件 | 通过 | 从零字节的硬链接条目追到后出现的载荷，还能逐段处理拼接的启动包。 | [体验](../../../tar-members--ef739a--p06/evidence/demo.txt) · [证据](../../../tar-members--ef739a--p06/evidence/v3-memory.txt) · [评审](reviews/P06/) |
| P07 | [触点制版](../../../braille-cells--ef739a--p07/) | 创作工具 | 通过 | 把原创曲线制作成多张六点盲文纸，从 PEF 读回后可逐点核对接缝。 | [体验](../../../braille-cells--ef739a--p07/examples/confluence/assembly.svg) · [证据](../../../braille-cells--ef739a--p07/evidence/v3-tests.txt) · [评审](reviews/P07/) |
| P08 | [印页边界](../../../folio-dsc--ef739a--p08/) | 实用独立软件 | 通过 | 在内嵌文档、字节块及伪页标中找出真实物理页，并直接复核字节摘要。 | [体验](../../../folio-dsc--ef739a--p08/evidence/marked-fingerprints.json) · [证据](../../../folio-dsc--ef739a--p08/evidence/v3-allocation.txt) · [评审](reviews/P08/) |
| P09 | [联系人属性溯源](../../../contact-lineage--ef739a--p09/) | 实用独立软件 | 通过 | 两份 vCard 重新编号后仍能定位同一属性；遇到一对多关系，列出直接见证行。 | [体验](../../../contact-lineage--ef739a--p09/evidence/collision-witnesses.json) · [证据](../../../contact-lineage--ef739a--p09/evidence/v3-tests.txt) · [评审](reviews/P09/) |
| P10 | [山坡围虎](../../../terrace-herd--ef739a--p10/) | 完整游戏 | 通过 | 分别执虎和执羊，在五次跳吃或围困中取胜；再挑战残局中唯一能保证获胜的第一步。 | [体验](../../../terrace-herd--ef739a--p10/index.html) · [证据](../../../terrace-herd--ef739a--p10/evidence/desktop.png) · [评审](reviews/P10/) |
| P11 | [摩尔纹对版](../../../moire-folio--ef739a--p11/) | 视觉与交互 | 通过 | 拖动第二张线版，冻结稍纵即逝的干涉图案，导出带相同套准标的两张 SVG。 | [体验](../../../moire-folio--ef739a--p11/index.html) · [证据](../../../moire-folio--ef739a--p11/evidence/mobile.png) · [评审](reviews/P11/) |
| P12 | [距离还原簿](../../../turnpike-proof--ef739a--p12/) | 基础系统 | 通过 | 同一袋十五段距离可对应两把不同刻度尺；在给定搜索预算内检查证书和解集是否完整。 | [体验](../../../turnpike-proof--ef739a--p12/evidence/homometric.json) · [证据](../../../turnpike-proof--ef739a--p12/evidence/verification.json) · [评审](reviews/P12/) |
| P13 | [最短缺串](../../../missing-ribbon--ef739a--p13/) | 基础系统 | 通过 | 为所有最短缺失子序列精确计数，按序号直接取出一个，并生成能独立核对的证书。 | [体验](../../../missing-ribbon--ef739a--p13/evidence/v3/alternate.json) · [证据](../../../missing-ribbon--ef739a--p13/evidence/v3/summary.json) · [评审](reviews/P13/) |
| P14 | [弦图见证](../../../chordless-atlas--ef739a--p14/) | 基础系统 | 通过 | 从稠密图提取可复核的消除序和最大团，遇到反例则给出无弦长环。 | [体验](../../../chordless-atlas--ef739a--p14/evidence/v3-summary.txt) · [证据](../../../chordless-atlas--ef739a--p14/evidence/scaling-v3.txt) · [评审](reviews/P14/) |
| P15 | [朗诵拍谱](../../../lantern-meter--ef739a--p15/) | 创作工具 | 通过 | 选两句诗，跟着预备拍进入朗诵，在变速和整拍换气处逐帧核对练习轨。 | [体验](../../../lantern-meter--ef739a--p15/evidence/night-ferry.wav) · [证据](../../../lantern-meter--ef739a--p15/evidence/v3-excerpt.txt) · [评审](reviews/P15/) |
| P16 | [岩相判读树](../../../ice-core-log--ef739a--p16/) | AI 工作流 | 通过 | 训练可解释的岩相分类树，再把十口井逐一留出，查看准确率增益与少数岩相的漏判。 | [体验](../../../ice-core-log--ef739a--p16/evidence/predictions.jsonl) · [证据](../../../ice-core-log--ef739a--p16/evidence/well-accuracy.png) · [评审](reviews/P16/) |

四项实用软件分别根据滚动字幕用户的实际片段、启动包的硬链接规范与真实归档、印前处理的页边界需求，以及通讯录同步的多值身份示例立项。每项都保留了需求依据、实现取舍与复现实物。[回行](../../../caption-clock--ef739a--p05/EVIDENCE.md) · [启动包硬链接清单](../../../tar-members--ef739a--p06/RESEARCH.md) · [印页边界](../../../folio-dsc--ef739a--p08/RESEARCH.md) · [联系人属性溯源](../../../contact-lineage--ef739a--p09/README.md)

## 从两件作品开始

![山坡围虎的实际残局分析界面](../../../terrace-herd--ef739a--p10/evidence/study-variations.png)

《山坡围虎》的残局列出五种开局，只有 C2 → C3 能应对所有防守并保证第五次跳吃。[实际操作与独立复核](reviews/P10/p15-final.md)

![摩尔纹对版桌面界面，线版与印制控制同屏](../../../moire-folio--ef739a--p11/evidence/desktop.png)

《摩尔纹对版》可以把相位定在小数位置，导出印版，在新浏览器环境重开并逐字节对照 SVG。[重开与导入复核](reviews/P11/p14-final.md)

## 研究复现

![四项 V1 实验的原始测量对照](studies.png)

图中 P01 为长度 1,024 的两组原始计时，P02 为预算 128 的精确和实测风险比，P03 为每档 48 个多项式的实根合并或消失次数，P04 为每组 120 例达到最优箱数的次数。P01 的 V2 平衡了首运行顺序，V3 缩小了交叉区间。绘图使用 Python 与 Matplotlib，运行 `python3 plot_studies.py` 可从已保存的数据复现。各项目的复验另见表格内链接。

| 研究 | 修正或扩展后的观察 |
|---|---|
| P01 | 长度 1,024 的乱序与倒序输入出现不同的性能交叉区间。独立计时重放中，倒序边界移动了一个网格点。[计时及重放](reviews/P01/p13-final.md) |
| P02 | 固定权重、扫描 62 个配额时，反序配对在 56 个配额降低方差，在另外 6 个配额增加方差。[精确计算及独立复核](reviews/P02/p13-final.md) |
| P03 | 两次碰撞可以近到只靠低精度隔离无法辨认中间区间。用间距 2⁻¹⁰⁰ 的初始根，V4 给出了两个事件与三个开放区间的内部见证。[反例与修复](reviews/P03/p13-final.md) |
| P04 | 在给定小实例普查中找到了两种启发式各自胜出的输入。更深的剪枝在同组对照下把搜索节点从 2,018,437 减到 8,200，仍能验证最优解。[消融与独立重算](reviews/P04/p13-final.md) |

## 获取与运行

可从作品目录直接下载单个示例，也可用稀疏检出只获取这一批的完整项目。以下命令在有 Git 和 Python 的终端执行。

```sh
git clone --depth 1 --filter=blob:none --sparse https://github.com/juglanshutao-sudo/codex-random.git
cd codex-random
git ls-tree -d --name-only HEAD | grep -- '--ef739a--p' | git sparse-checkout set --stdin
git sparse-checkout add _lab/batches/20261202-ef739a
```

P03 需要 SymPy，两个网页项目可用现代浏览器从本地 HTTP 服务打开。要运行整批含浏览器的验证，还需 Node、Chromium 和 Python Playwright，详见项目各自的依赖说明。P10 与 P11 的示例各在自己的目录单独启动，浏览器打开 `http://127.0.0.1:3000/`。

## 执行与边界

- 共享登记采用 lab/coordination，16 条记录占连续序号 481–496。多次非快进拒绝触发重读和重新选题。主工作树与登记、主分支整合工作树相互隔离。详见 [候选池与冲突记录](discovery.md) 及 [登记提交](https://github.com/juglanshutao-sudo/codex-random/commit/cd03be9b45c9fe569fe1f77de4b540390da76b31)。
- 并发上限为 7 个活动智能体，包含主智能体。16 个槽位由独立上下文 /root/p01 至 /root/p16 分波负责，评审在未参与对应实现的上下文执行。四个探索项目各有至少三名独立评审，其余十二个各有至少一名。P10 的残局预言机由额外开发助手 /root/p10/oracle 编写，独立评审由 /root/p15 承担。
- 运行环境为 Linux，主要使用 CPython、Node、Chromium、Playwright；数值根实验另使用 SymPy，物理印刷和真实盲文压印未经设备验证。两种网页作品的证据来自 Chromium。研究结论受各实验的样本、数值模型和预算约束。P16 采用署名的 FORCE 2020 派生数据，试验评估不代表任意矿区或钻孔。[数据授权和生成记录](../../../ice-core-log--ef739a--p16/data/NOTICE.md)
- 本批源码检查点为 [b3cb114f7ca0](https://github.com/juglanshutao-sudo/codex-random/commit/b3cb114f7ca03eb239513ba5947b939d964193ef)。批次回归工具在临时副本中运行，请从完整仓库执行 `python3 _lab/batches/20261202-ef739a/verify.py --browser`。浏览器测试需要 Chromium 和 Python Playwright。最终全批运行通过 132 项 Python 单元测试、14 条 CLI 示例、13 项棋局引擎测试，以及两个作品的浏览器流程。[完整运行记录](verification.txt)
- 每项均在原始审查记录保留问题和反例，在终审核验中标明复验版本与条件。批次主智能体负责 P06–P09 的部分实现修正和深化，独立复验者与这些修改者分开。源码、审查和索引位于仓库，浏览器作品没有单独公开部署。

## 各项目运行方式

### [最长公共子序列的性能交叉点](../../../scar-front--ef739a--p01/)

同样长的两串，何时稀疏匹配输给位并行？交叉区间可用真实计时逐项复核。

在项目目录运行 `python3 scar.py compare BANANA ATANA`。[使用说明](../../../scar-front--ef739a--p01/README.md) · [样例](../../../scar-front--ef739a--p01/evidence/v3/summary.json) · [独立审查](reviews/P01/)

### [反转排列能省下多少投票权样本？](../../../pivotal-deal--ef739a--p02/)

同一套选民，仅改变门槛就可能让反序采样从降低误差变成放大误差。

在项目目录运行 `python3 pivotal.py compare --weights 5,3,2,1,1 --quota 7 --budget 128 --seed 0`。[使用说明](../../../pivotal-deal--ef739a--p02/README.md) · [样例](../../../pivotal-deal--ef739a--p02/evidence/quota-paper.csv) · [独立审查](reviews/P02/)

### [根的敏感边界](../../../root-bracket--ef739a--p03/)

看到幂基微扰何时令两个实根相撞，并区分端点排序与沿路径的根身份。

在项目目录运行 `python3 rootlab.py case examples/nearby-events.json`。[使用说明](../../../root-bracket--ef739a--p03/README.md) · [样例](../../../root-bracket--ef739a--p03/examples/nearby-events.json) · [独立审查](reviews/P03/)

### [货架余量](../../../shelf-pressure--ef739a--p04/)

两种降序装箱法各有胜例，装箱证书和剪枝消融揭示了差距发生在哪一步。

在项目目录运行 `python3 shelf.py examples/ffd_wins.json`。[使用说明](../../../shelf-pressure--ef739a--p04/README.md) · [样例](../../../shelf-pressure--ef739a--p04/examples/ffd_wins.json) · [独立审查](reviews/P04/)

### [回行](../../../caption-clock--ef739a--p05/)

为滚屏重复和真实重说保留逐行来源，允许编辑者把有歧义的决定保存并重放。

在项目目录运行 `python3 rollup.py examples/harbor.vtt`。[使用说明](../../../caption-clock--ef739a--p05/README.md) · [样例](../../../caption-clock--ef739a--p05/examples/harbor.srt) · [独立审查](reviews/P05/)

### [启动包硬链接清单](../../../tar-members--ef739a--p06/)

从零字节的硬链接条目追到后出现的载荷，还能逐段处理拼接的启动包。

在项目目录运行 `python3 inode_ledger.py evidence/libarchive-rescue.cpio --segments-jsonl`。[使用说明](../../../tar-members--ef739a--p06/README.md) · [样例](../../../tar-members--ef739a--p06/evidence/demo.txt) · [独立审查](reviews/P06/)

### [触点制版](../../../braille-cells--ef739a--p07/)

把原创曲线制作成多张六点盲文纸，从 PEF 读回后可逐点核对接缝。

在项目目录运行 `python3 plot.py examples/confluence.plot new-sheets`。[使用说明](../../../braille-cells--ef739a--p07/README.md) · [样例](../../../braille-cells--ef739a--p07/examples/confluence/assembly.svg) · [独立审查](reviews/P07/)

### [印页边界](../../../folio-dsc--ef739a--p08/)

在内嵌文档、字节块及伪页标中找出真实物理页，并直接复核字节摘要。

在项目目录运行 `python3 folio_dsc.py examples/marked.ps --fingerprint`。[使用说明](../../../folio-dsc--ef739a--p08/README.md) · [样例](../../../folio-dsc--ef739a--p08/evidence/marked-fingerprints.json) · [独立审查](reviews/P08/)

### [联系人属性溯源](../../../contact-lineage--ef739a--p09/)

两份 vCard 重新编号后仍能定位同一属性；遇到一对多关系，列出直接见证行。

在项目目录运行 `python3 lineage.py examples/sync-left.vcf examples/collision.vcf`。[使用说明](../../../contact-lineage--ef739a--p09/README.md) · [样例](../../../contact-lineage--ef739a--p09/evidence/collision-witnesses.json) · [独立审查](reviews/P09/)

### [山坡围虎](../../../terrace-herd--ef739a--p10/)

分别执虎和执羊，在五次跳吃或围困中取胜；再挑战残局中唯一能保证获胜的第一步。

在项目目录运行 `python3 -m http.server 3000 --bind 127.0.0.1`。[使用说明](../../../terrace-herd--ef739a--p10/README.md) · [样例](../../../terrace-herd--ef739a--p10/index.html) · [独立审查](reviews/P10/)

### [摩尔纹对版](../../../moire-folio--ef739a--p11/)

拖动第二张线版，冻结稍纵即逝的干涉图案，导出带相同套准标的两张 SVG。

在项目目录运行 `python3 -m http.server 3000 --bind 127.0.0.1`。[使用说明](../../../moire-folio--ef739a--p11/README.md) · [样例](../../../moire-folio--ef739a--p11/index.html) · [独立审查](reviews/P11/)

### [距离还原簿](../../../turnpike-proof--ef739a--p12/)

同一袋十五段距离可对应两把不同刻度尺；在给定搜索预算内检查证书和解集是否完整。

在项目目录运行 `python3 turnpike.py solve examples/homometric.json`。[使用说明](../../../turnpike-proof--ef739a--p12/README.md) · [样例](../../../turnpike-proof--ef739a--p12/evidence/homometric.json) · [独立审查](reviews/P12/)

### [最短缺串](../../../missing-ribbon--ef739a--p13/)

为所有最短缺失子序列精确计数，按序号直接取出一个，并生成能独立核对的证书。

在项目目录运行 `python3 catalog.py examples/ordered.json --rank 2`。[使用说明](../../../missing-ribbon--ef739a--p13/README.md) · [样例](../../../missing-ribbon--ef739a--p13/evidence/v3/alternate.json) · [独立审查](reviews/P13/)

### [弦图见证](../../../chordless-atlas--ef739a--p14/)

从稠密图提取可复核的消除序和最大团，遇到反例则给出无弦长环。

在项目目录运行 `python3 atlas.py summary examples/reading-room.json`。[使用说明](../../../chordless-atlas--ef739a--p14/README.md) · [样例](../../../chordless-atlas--ef739a--p14/evidence/v3-summary.txt) · [独立审查](reviews/P14/)

### [朗诵拍谱](../../../lantern-meter--ef739a--p15/)

选两句诗，跟着预备拍进入朗诵，在变速和整拍换气处逐帧核对练习轨。

在项目目录运行 `python3 lantern_meter.py examples/rain-listener.lm --lines 3-4 --count-in 3`。[使用说明](../../../lantern-meter--ef739a--p15/README.md) · [样例](../../../lantern-meter--ef739a--p15/evidence/night-ferry.wav) · [独立审查](reviews/P15/)

### [岩相判读树](../../../ice-core-log--ef739a--p16/)

训练可解释的岩相分类树，再把十口井逐一留出，查看准确率增益与少数岩相的漏判。

在项目目录运行 `python3 facies.py predict evidence/force-run/model.json examples/interval.csv`。[使用说明](../../../ice-core-log--ef739a--p16/README.md) · [样例](../../../ice-core-log--ef739a--p16/evidence/predictions.jsonl) · [独立审查](reviews/P16/)
