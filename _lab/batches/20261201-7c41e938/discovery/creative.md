# 第二轮选题，2026-12-01 UTC

因远端活跃登记增加而更换初选。独立查重员 coordcheck 在 ec066f13 的 400 项中逐项比较。姓名、编号和目录以主智能体的已接纳登记为准。参照均实际查阅其文字、代码文档或规则，未运行第三方商业实物。使用普通 Linux CPU，Python，图形/声音作品另需栅格化或 PCM 读回、播放工具。

## P09 三色缆结 / Fox Strand

玩家给结图上的完整弧段着色。每个交叉必须同色或三色全异，同时完成非平凡全图，题面逐步加入限制与给定弧色。输入为原创建模的辫闭包及玩家动作，输出是可保存游戏、局部错误定位、唯一解证明和可打印题集。Knot Cabinet 是选投影和过线留白的制图工具，Braid Group 是自同构计算。本题体验在于用局部规则推断全局赋色。两项难点是从上下穿正确追踪整条弧、消除全图换色的对称冗余并给得到信息的提示。最大未知是检查点会不会使谜题只剩顺序填空。验收包括手算三叶结（3个平凡、6个非平凡有名颜色解）、无解线索、互相可区分的解、正反交叉和状态还原，额外检查每题线索移除的效果。价值为可论证的逻辑游戏。

- 读 Utah Math Circle《Cutting, Pasting and Coloring》的结图拼接与三色条件。参照以肉眼可跟踪的局部约束进入全局推理。[活动原件](https://www.math.utah.edu/mathcircle/contest/02-03contest5.pdf)
- 读 SageMath Link.colorings() 文档与具体示例，关注多个 PD 边属于同一整弧且用同一色。参照枚举结果的可复算性。[SageMath](https://doc.sagemath.org/html/en/reference/knots/sage/knots/link.html)
- 读 KnotInfo 的数据库下载说明，区分 PD 编码、Knotscape/SnapPy 图版及镜像。参照图和拓扑数据共同标注的可追溯性，独立生成题图。[KnotInfo](https://knotinfo.org/homelinks/database_download.php)

## P10 蜡层星卵 / Wax Reserve

观众从原创蛋纹终稿中选择留色区域，将浅至深的浸染逆向分解成每轮新增蜡、累积保护区和染色效果，回放揭蜡并导出逐层图样。其核心是“首次保护决定终色”的不可逆工序；overprint-studio 管理油墨叠印与套准。本题需正确处理跨蛋壳经线的图形连续和每层掩模的互斥/累积关系。最大未知是普通颜色图案转换为蜡线后在极点变得不可辨。以原样回放逐像素比对、经线拼接、同色空层与细节边界验证；将色名、编号和形状并用，实物染色与色化学不在数字验证内。展示原创设计、分步版和复现实例。价值为创作及了解先留白后上色的真实工艺顺序。

- 读加拿大历史博物馆“Ukrainian Easter Egg”藏品与教学叙述，蜡在每轮封存该阶段颜色，在最深色之后去除。需求依据为创作者必须按层规划保留区域。[Canadian Museum of History](https://www.historymuseum.ca/teachers-zone/history-box/modern-canada/ukrainian-easter-egg/)
- 读 Pysanky.info 成人手册逐步留白、留黄和浸染步骤，可追赶每一步新添笔画可辨识。[手册](https://www.pysanky.info/Downloads/Pysanka_files/Booklet%20New%20Adult%20Handout%20%28English%29%202018%20Updated%20C.pdf)
- 查美国国会图书馆所存《How to Make Pysanky》图示和多阶段设计。参照作品图与工具流程并置，素材与花纹自行设计。[馆藏文献](https://tile.loc.gov/storage-services/public/gdc/00102328358/00102328358.pdf)

## P11 环胜骰局 / Counterface Circuit

玩家在面值库存、锁面和步数约束下交换骰面，使每条目标边有指定幅度的严格胜率优势。用全套有序面对精确裁判，储存编辑序列、回放并找出最弱边；进阶关可比较一次与两次独立投掷合计的逆转。项目区别于 brassbluff 的多人虚张声势、quorum-dice 的抽样。这是构造有向循环的单人解谜。难点为处理含平局的胜负关系和对多重集去重使提示搜索可行。主要未知是允许步数内能否给出具体而有趣的修复。用36个可能结果核对单骰、两骰卷积分布和穷举检查固定小关最短解。三关应各有合法完成路径，并有一条失败路线、存档重开、锁面约束和不会泄露答案的提示。无需外部数据和实体骰。价值为构造概率反直觉。

- 读 Cambridge NRICH “Non-Transitive Dice”的挑战与学习者逐对情形表。参照可视化解释为何没有全局最强骰。[NRICH](https://nrich.maths.org/problems/non-transitive-dice)
- 读 Maths Gear 的 Grime Dice 作品说明与同值骰对（两掷）产生的不同优势关系。参照可继续深挖的二级目标。[Maths Gear](https://mathsgear.co.uk/collections/all/products/non-transitive-grime-dice)
- 读 Conrey 等《Intransitive Dice》开头与 Efron 四骰每条边 2/3 的实例，作为验证对战矩阵的固定例。本项目不声称完成一般最优构造证明。[作者论文](https://aimath.org/~kaur/publications/89.pdf)

## P12 雨落器皿 / Rain Vessels

听众从孤立水滴、屋檐急流到雨停后延迟落下的末滴，借左右声场和音色感受不同容器蓄水。二态强度过程控制降雨密度，局部撞击与气泡声激发材质模态，液位随累积与泄流反馈到下一滴的声响。输入为原创场景谱和固定种子，输出立体声作品、各物件分轨、事件级音色及液位表和过程示意。Drop Score 是落球撞音条编曲，Porcelain Hours 是可计谱乐句的陶器合奏。此作以累计水量反馈和随机雨滴营造连续环境。两项难点是将与水面接触的液滴与器壁声区分，并在密集雨段保护瞬态、声场与尾音。最大未知是听众能否区分高低液位。验证种子重现、无雨/排空边界、不同声道轨能量、控制液位改变而保持滴落事件的配对渲染、读回母带实播与安静结尾。强度与模态参数为艺术建模，不宣称可预测实物测量。价值为原创声景与可循证的声音因果。

- 读 Van den Doel ICAD 2004 液体合成论文，作者从单气泡模型与统计性激励构成雨声。参照孤滴与稠密音层的连贯过渡。[论文](https://repository.gatech.edu/bitstreams/d5d2bbeb-62d6-47fa-960d-8524b5a987ee/download)
- 读 Cornell《Harmonic Fluids》作者项目对模拟气泡与同步液滴声的说明。参照可从事件定位到音频瞬态，使用自己的合成配方。[项目](https://research.cs.cornell.edu/HarmonicFluids/)
- 读 DAFx 2011 声纹理研究对 modal impact、noise impact、chirp 和噪声原子的讨论。参照将击壁、滴水和底噪拆分、留下可听消融。[文章](https://dafx.de/paper-archive/2011/Papers/30_e.pdf)

## P11 最终候选 · 听号房 / Selector Nocturne

环胜骰局与后来读取的 dice-foundry 的优势环逆向求面值直接重叠，留作查重历史。新的听号房是一部离线机械声景：在一座虚构的小交换局输入三位本地号码，接线员听到脉冲组推动选择器，继电器寻空闲干线，末级选线后发出占线、振铃或接通尾声。成果为可播放声音小品及可读事件总谱；改变数字、占用表和随机种子可重演与比较。模型将三个同时发生的声部区分为拨盘接点、机房选择臂、听筒回音。固有难点是号码 0 的十脉冲与击发时间边界，以及分清群选自动寻线与末级按号定位。最大未知是双声场及音色能否在不看文字时表明哪个环节正在发生。以 0、多位相同、跳过占用干线、全忙、末端占线和接通情境核对逐样本事件/输出、听取导出音频。声音由代码原创合成，机械离散逻辑为艺术模型，机房为虚构场景，不宣称特定殖民地使用了后来制定的音调表。普通 CPU、标准 PCM 解码播放即可。价值为聆听动作和机械因果的声音作品。c2f8395f 快照中交换机、寻线和电话相关记录未见直接相同项目；与 Porcelain Hours 的旋律合奏及 Rain Vessels 的随机液位反馈区别在于离散拨号过程决定作品。 

- 阅读 Science Museum Group 馆藏 1897–1898 Strowger switch 的说明。磁铁推动选择臂升至对应层，再旋转至触点，末两位决定末级位置。参照两个动作可分别核对。[馆藏记录](https://collection.sciencemuseumgroup.org.uk/objects/co33198)
- 阅读 Dean Forest Railway Telecoms《Introduction to Strowger》第 1–2 页，群选与末级选择器的动作不同，所选层无空闲出口时返回忙信号。参照自动试线与指定末位的差异。[技术资料](https://www.dfrtelecoms.org.uk/pdf/basicex.pdf)
- 阅读 IETF RFC 4733 的美国拨号/忙音频率及音响节奏说明，选择其中一套明确命名的现代听筒声部配方，与合成机械音分别列出。采用 350+440 Hz 连续拨号、480+620 Hz 各半秒忙音等音响词汇；不使用 RTP 或外部电信服务。[RFC 4733](https://www.rfc-editor.org/rfc/rfc4733.html)
