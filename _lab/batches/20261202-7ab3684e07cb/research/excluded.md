# 首轮筛除项及依据

## 四综织机的缺线

给手织者从残缺经纬组织图恢复指定综框数可执行的穿综与提综表。不同经线若在同一纬行均已知而互异，则连冲突边；将图按综框数着色，同色经线可共用一综，纬行求提综并正向重建。难处是未知格有多种补全、设备实际提综方式会增加限制。需求证据来自 AdaCAD 的操作教程，作者用 24 综设备将图案变成可织结构再检查 WIF。[AdaCAD 使用案例](https://docs.adacad.org/docs/learn/tutorials/draft-as-graphic/)

Griswold 给二值组织图至编织图和 WIF 的程序，可比直接情况下的综数和穿综。[From Drawdown to Draft](https://handweaving.net/textile-documents/248/from-drawdown-to-draft-a-programmer-s-view.html) AdaCAD 草图编辑器包含多种织机、直接改底纹和导出，表明成品应指明 loom 类型。[AdaCAD 编辑器](https://docs.adacad.org/docs/reference/interface/draft_editor/) weaveDraft 从 WIF 反建组织图，提供数据来回复核与浮长指标参照。[weaveDraft](https://cran.r-project.org/web/packages/weaveDraft/vignettes/weaveDraft.html)

最大不确定性是未知格逆推是否足以形成独立作品。验证需正向还原全部已知格、小图穷举最少综及不可行对照。仓内 inverse-weave-lab 与核心操作相撞，撤销。

## 纸条折成一句话

按双面纸条反复作全层平折，由层序和翻面恢复一串文字，并提供可打印纸谜。Arkin 等明确区分简单折叠模型，给出一维可折叠判定与折法重建。[When Can You Fold a Map?](https://erikdemaine.org/papers/MapFolding/) Flat-Folder 通过折痕求层叠关系并检查折平状态，可比对「最终图与过程不同层次」的呈现。[Flat-Folder](https://github.com/origamimagiro/flat-folder) 纸条厚度优化研究以层数和折平方案为指标，提供有界游戏的搜索尺度讨论。[Folding a Paper Strip to Minimize Thickness](https://arxiv.org/abs/1411.6371)

难处是全堆翻转的层序和有向正反面，以及图示移动与纯纸叠层观察的对应。最大不确定是厚纸、双面打印错位及藏入内侧的文字让玩家无法读出。验收需验证每个合法折步、纸面核对能见片段、整套手工可演并有唯一可读字谜。仓内 crease-parliament--228c491e5f--p11 已将端部连续票堆逆序翻面覆盖相邻堆，双向玩法差距不足，撤销。

## 这次读取能发生吗

通过并发读写区间寻找可解释返回值的串行化顺序。Porcupine 以可执行模型加有时间的调用／返回检查线性化并产生 HTML 视图，作者列出 MIT 6.5840 课程 KV 存储的实际使用动机。[Porcupine](https://github.com/anishathalye/porcupine) Knossos 的 CAS register 有失败历史示例，能导出关键区间的 SVG。[Knossos](https://github.com/jepsen-io/knossos) Jepsen 的模型资料明确非重叠调用的实时顺序及每操作瞬时发生的语义，可指导设置起始值、成功／失败和端点边界。[Linearizability](https://jepsen.io/consistency/models/linearizable)

两个难点是检查器对相交与紧接区间的稳定定义、提取冲突时错误删除可产生读值的写操作。可保持写操作、放宽观测约束求极小不可满足核心；不保证全局最少。最大不确定是短记录能否覆盖误判所需现象；应以小实例全排列及独立模型对照，展示通过顺序、失败时的穷尽证明、同值写多义性。历史 history-witness 已有同类历史解释与故障证据，撤销。

## 后续备选复筛

项目负责人核对 Fox Thread 已以闭辫交叉的 Fox 三色关系被登记，Tableau Post 已实现 RSK 表对应，二者均不能纳入本批。初筛搜索“Fox color／三色染色”等同义词未匹配“Fox三色关系”或“色线索”，进一步复查必须同时读图像的中英文主题和动词，并行检查全量登记、索引与机制字段。P15 最终选题由负责人另行登记。
