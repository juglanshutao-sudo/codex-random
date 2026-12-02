# 一手参照、实际阅读范围与原创边界

原 V1 调研已在首次执行中阅读下列作者/项目材料。恢复版本于 2026-12-02 再次访问并核对：Puzzlecad 教程/README/license、论文低分辨率全文、BurrTools 检视章节与其旧版官方求解章节。部分 SourceForge 单页直接访问本次报错，使用官方站点已索引的完整求解章节补齐；不把报错页面当作本次成功获取的全文。

## 1. BurrTools — 装配、拆解与可重开比较

资料：[Solving Puzzles（官方旧版章节，stable-0.4）](https://burrtools.sourceforge.net/repos/stable-0.4/doc/node8.html)、[Inspecting Results（0.6.0 用户指南）](https://burrtools.sourceforge.net/gui-doc/InspectingResults.html)。原阅读入口另有 [SolvingPuzzles1.html](https://burrtools.sourceforge.net/gui-doc/SolvingPuzzles1.html)。

实际阅读了装配/拆解区别、保存中断求解及版本/修改后的恢复限制、按层级排序、动作滑块反放与群组动画优化。由此采用独立动作证书、明确首抽层级与可逆演示；不能把无重叠拼装等同可拆解。创作者保存设计、比较解、查看动作的工作流有直接文档依据。

差异：本项目只在作者给定装配上做有界整数轴向拆解，最多 8 件，不枚举所有装配，不提供其 GUI、晶格族或成熟的大规模引擎。V1 没有保存搜索前沿；1.1.0 的 V3 已实现版本/内容绑定恢复，实跑验证见 `evidence/v3/run/search-matrix.json`。没有复制 BurrTools 源码、示例或媒体。

## 2. Aaron Siegel / Puzzlecad — 模型、尺寸与公差

资料：[作者教程 Introduction to Puzzle Modeling](https://www.puzzlehub.org/tutorials/puzzle-modeling)、[官方仓库 README](https://github.com/aaron-siegel/puzzlecad)、[仓库 LICENSE](https://github.com/aaron-siegel/puzzlecad/blob/master/LICENSE)。

实际阅读完整入门教程、README 和混合许可说明。教程解释 OpenSCAD→STL、BurrTools 转换入口、体素毫米格距和每件内退造成的双倍接合间隙。采用清楚的格距/内退/间隙术语及可编辑 SCAD。教程明确面向自行建模与改现有设计，支持“让创作者改拼件并产出模型”的需求推断；没有进行用户访谈或估算市场规模。

差异：本项目不是 Puzzlecad 调用封装，不包含其斜面、倒角、多种晶格或连接器体系。制造网格由本项目的整件正交侵蚀独立生成。Puzzlecad 库为 MIT，仓库中的拼图模型另为 CC BY-NC-ND 3.0；这里没有复制任何模型，也未把库许可误用于第三方几何。

## 3. Song、Fu、Cohen-Or — Recursive Interlocking Puzzles

资料：[作者项目页](https://sutd-cgl.github.io/supp/Publication/projects/2012-SIGAsia-Interlock/index.htm)、[作者低分辨率 10 页论文](https://www.cse.cuhk.edu.hk/~cwfu/papers/recurpuzzle/download/paper.lowres.pdf)、[DOI 10.1145/2366145.2366147](https://doi.org/10.1145/2366145.2366147)。ACM TOG 31(6)，2012，Article 128。

实际阅读引言、严格互锁定义、§4 的构造条件、§5 的局部阻挡构造、结果/限制讨论。关键启发是单件都被阻挡仍不代表子群组被阻挡，递归互锁还要求移除后剩余至少三件继续满足条件。采用所有真子集检查和单列严格递归前缀。

差异：论文使用构造性局部条件保证递归互锁；本项目用小规模候选生成和有界 BFS，不声称复现论文的构造保证或大规模性能。论文所述模型排除了小幅部分平移，而本项目显式允许整格预移。三套作品首抽级别 1/2/3、严格前缀 1/0/0，后两者不被宣传为论文意义上的严格递归互锁。没有复制论文模型、图片或文本。

## 本项目的原创部分与需求判断

原创几何从固定种子的连通区域生长候选中筛选，冻结在 JSON；合并 A/C 与转移单一体素的改动有可复验来源。搜索、扫掠验证、网格侵蚀、审计和绘制代码独立实现。BFS、占据差集、三角网格拓扑检查都是已知技术；价值在可重开创作、诚实的边界语义与贯通的制造/动作交付，不是算法新颖性宣称。

文档中以“需求推断”描述的结论来自这些作者工作流，不是统计事实。本项目的 MIT 许可覆盖本项目源码、原创设计与生成媒体；上游材料只作为引文链接保留，未作为分发内容收入。

## V3 新增实读：中断保存与 Python 标准库

2026-12-02 实际打开并阅读 BurrTools 0.6.0 官方 [Solving Puzzles](https://burrtools.sourceforge.net/gui-doc/SolvingPuzzles1.html) 的保存中断搜索、改变几何/版本后恢复限制。该资料验证了创作者继续未完成求解的已有工作流需求。本项目的节点内游标、pending admission 与双任务计数格式为独立实现，没有引入其保存格式或兼容声明。

实际阅读 Python 3.12 官方 [gzip](https://docs.python.org/3.12/library/gzip.html) 的 GzipFile filename/mtime、格式异常、compress 的时间戳/头部说明，因此使用 `GzipFile(filename='', mtime=0)`；不是假定每次真实会话的全部内容会字节相同。实际阅读官方 [signal](https://docs.python.org/3.12/library/signal.html) 的 Python handler 执行位置、异步异常风险和不可捕获信号，因此 handler 只记标志，主循环在原子边界保存。完整性校验、文件原子替换和算法语义仍以本项目实际测试为证据；没有从文档推导出断电持久性、恶意输入认证或任意异步时刻安全的额外保证。
