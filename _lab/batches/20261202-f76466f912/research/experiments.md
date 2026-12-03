# 20261202-f76466f912 · 数学/数值四题调查

本记录的数值见手算及独立枚举。四题保留已核实的参照、可检验的问题和边界。关键词在本批 catalog README 与 registry 定向筛选。验收抽样临时方案已剔除，既有 ballot-belt 做过有限批次单侧抽样。分割保形预测也有 Shockband 与加权协变量迁移旧题。

## P01 区组丢失以后，哪些处理差仍可估？

角色与动作：试验设计者面对六种处理、七个双槽批次，把两批各一个处理互换，选定 A−D 等处理差，逐个移除一整个批次，比对删前/删后所有处理对的可估性及精度。原始投注是两座三角通过 AD 接通。改排前后处理重复次数、每批容量、十四个实验单位完全相同。

假设：一次保边际交换就能使原先依赖单批的九对跨组三角处理差承受任意一次整批缺失。固定加性处理与区组效应，独立同方差误差，同块内每处理至多一次。误差方差未知时报告相对于 σ² 的系数。用 N 表示处理×区组关联，K 以块大小为对角，R 以处理出现次数作对角。消去区组效应得到 C=R−NK⁻¹Nᵀ。对比 d=eᵢ−eⱼ 可估当且仅当两顶点在同一共现分量，此时解 Cx=d 得 dᵀx。双槽时 C 为常规图拉普拉斯的二分之一。

难点一：跨分量也能从伪逆形式算出有限数，此时必须先查可估性，输出不可估。难点二：删块时需重算出现次数和连接，统计不可估对数；可估对的最大值不能代表含不可估对的全体最坏精度。异方差、随机区组、处理交互不能直接沿用这些数。

核验：初始 AB BC CA DE EF FD AD，互换 BC 的 C 与 EF 的 E 得 AB BE CA DE CF FD AD。用 SymPy 精确分数独立检验。原方案 A−D 为 2，删 AD 后 6/15 对可估，三角内部方差系数均 4/3。改排后原 A−D 为 6/5，删 AD 成 3，此时 15/15 全可估。七种单批丢失均如此。可另用投影消去区组、平衡三处理三双槽 4/3 及穷举任意一次合法交换交叉检验。未知：若所有可估对的最坏方差也列入排序，哪些等预算交换折中最好？预设同一对重复出现可以是不同批次。

参照一，Bailey、Cameron 对图拉普拉斯、有效电阻与处理差精度的统一推导。[Using graphs to find the best block designs](https://arxiv.org/abs/1111.3768)

参照二，Godolphin 关于二元区组整组损失与处理共现的原始论文，给失效情景选择提供依据。[The use of treatment concurrences to assess robustness](https://onlinelibrary.wiley.com/doi/10.1111/anzs.12119)

参照三，SAS OPTEX 用户指南给出按固定块大小计算与独立验证的平衡特例。[Balanced Incomplete Block Design](https://support.sas.com/documentation/cdl/en/qcug/66857/HTML/default/qcug_optex_sect038.htm)

查重：未见 incomplete block、concurrence graph、区组设计或删区组的同机制。普通图边失效不含处理对比方差，普通配方设计不处理按块投影。

## P02 一个相邻偏好能阻断一种轮换顺序吗？

角色与动作：双边配对研究者从左方最优配对出发，选择一个可执行轮换，走相反的顺序重放，再移动某人榜单里的一对相邻项，观察稳定配对的覆盖图是否从菱形变成链。固定同规模两侧、完全无并列严格偏好。

假设：原可任序执行的两个轮换可因一次相邻偏好交换产生先后关系。算法从每个左方现任之下搜索第一位更喜欢此人的右方，连向该右方现任。函数图每个有向环给出一个当前可消去的轮换；同步重配后再次检查。以左方最优匹配为原点逐次遍历，并为每个结果搜索阻挡对。独立小规模排列枚举为判定全集的第二条路线。

难点一：偏好变动亦可能改变轮换标识，应按有序配对转移做跨局面映射。难点二：偏序的约束须来自全集的可达关系，单条路径相邻不足以推出必要顺序。未知：固定例的所有单次相邻交换中哪些改变可交换性？小规模结果如何随偏好共同结构变化？

核验：从零编号，左偏好 [[3,1,0,2],[0,1,2,3],[1,3,2,0],[2,0,3,1]]，右偏好 [[2,3,0,1],[0,2,1,3],[1,3,0,2],[1,2,0,3]]。穷举 4! 个双射，检查每对双方是否更愿匹配，得四个稳定配对 1032、1230、3012、3210。只改左0为 [3,0,1,2]，剩 1230、3012、3210。原顶端 3012 可分别走 1032 或 3210，终到 1230。新图 3012→3210→1230。

参照一，Gusfield 从短表导出所有稳定伙伴和匹配的算法，用于实现轮换遍历。[Three Fast Algorithms for Four Problems in Stable Marriage](https://epubs.siam.org/doi/10.1137/0216010)

参照二，Irving、Leather 建立稳定婚姻计数与偏序反链的联系，并阐明为何规模应明确受限。[The Complexity of Counting Stable Marriages](https://epubs.siam.org/doi/abs/10.1137/0215048)

参照三，Karlin、Oveis Gharan、Weber 在第二节给出 exposed rotation 和 rotation poset 的明确定义，可逐步比对环和匹配集合。[A Simply Exponential Upper Bound on the Maximum Number of Stable Matchings](https://homes.cs.washington.edu/~rtweber2/StableMatchingSTOC.pdf)

查重：Partner Witness 与稳配证词侧重指定配对可达、阻挡证书或两端极值。这里的输入扰动改变两项重配的可交换性，输出整张覆盖图和丢失路径。

## P03 同一条回归线，逐点 95% 和整线 95% 各覆盖多少？

角色与动作：回归分析者选固定非退化设计，设置信心水平、样本量及预测位置；同一批模拟数据重复拟合，对点、可调有界区间及整条真均值线分别计覆盖。预测对象为均值曲线，基于独立同方差正态误差的线性模型。

假设：即使每个预先固定点有 95% 覆盖，常规 t 带覆盖整条线概率也只有约 86.7%（n=12）；Working–Hotelling 带达到 95%。以 s²=RSS/(n−2)、v(x)=(1,x)'、h=v'(X'X)⁻¹v，带为 ŷ±c·s√h。WH 系数 c=√(2F₂,ₙ₋₂(1−α))，点态 c=tₙ₋₂(1−α/2)。Q=(β̂−β)'X'X(β̂−β)/s²，整线覆盖等价于 Q≤c²，Q/2 服从 F₂,ₙ₋₂。子区间可查端点和标准化误差比的内部驻点，不依赖绘图网格。

难点一：图上有限像素不保证整线覆盖，在极端斜率时最大值可取于无穷方向，二次型判定避免遗漏。难点二：拒绝常数设计和 n≤2，分开一次样本与重复试验频率，蒙特卡洛应附二项标准误。未知：固定范围在标准化设计中心附近时，实际覆盖如何随区间扩张靠近整线理论？

核验：SciPy t、F 独立算得 n=12、95% 时 t=2.228138852，WH=2.864549184，F_CDF(t²/2)=0.8667479073，WH 整线覆盖 0.95。n=6、24、120 点态整线覆盖依次为 .8832904、.8597303、.8546867。坐标作仿射变换应保留 Q、覆盖事件。

参照一，Wynn、Bloomfield 讨论线性组合置信区间和 Working–Hotelling 带的目标。[Simultaneous Confidence Bands in Regression Analysis](https://academic.oup.com/jrsssb/article/33/2/202/7027195)

参照二，Lehmann、Romano《Testing Statistical Hypotheses》第九章给出回归线上同时带公式、自由度和线性组合解释。[Simultaneous Inference, Example 9.5.3](https://sites.stat.washington.edu/jaw/COURSES/580s/582/HO/Lehmann_and_Romano-TestingStatisticalHypotheses.pdf)

参照三，R 包作者给出 plotFit 在同一次拟合中以无调整及 Scheffé 绘制点态、同时带的参考路径。[investr manual](https://cran.rstudio.org/web/packages/investr/refman/investr.html)

查重：未见 Working–Hotelling、Scheffé 或同时置信带同题。Shockband 测预测分布迁移；这里估计高斯均值直线，目标是整个连续自变量域的同时覆盖。

## P04 优先记录事件的离散时间中，直接翻转标签会高估随访吗？

角色与动作：随访摘要的分析者选择观察表或生成独立离散 T、C，按 X=min(T,C)、δ=1{T≤C} 观测，调 T 和 C 分布或同刻发生概率。逐行审查原事件、原删失、风险集、两种删失生存曲线与中位数，同时查看观察时间中位数供区分目标。估计的是无事件阻断时潜在观察终点 C 的分布，独立 T、C 和足够支持才有总体解释。

假设：优先记录原事件时，在 Y 人中发生 d 个事件及 c 个删失，校正因子 1−c/(Y−d)。直接翻转是 1−c/Y，同刻有两种记录时后者更大；在交叉 .5 的时间附近会改变中位数，或使它未达。无删失时不乘因子，避免 0/0。无同类混合并列时两算法相同。

难点一：若连续真实时间先判定状态再舍入，时间内先后丢失，此机制不能无条件声称恢复原未舍入的潜在曲线。难点二：若最后只有原事件且 Ĝ>.5，中位数未达，不能用最后观察时刻代入。未知：删失率、事件率和粗粒度时钟如何改变跨越 .5 的机会和偏差？

核验：(1,E),(1,E),(1,C),(2,E) 的首时点 Y=4、d=2、c=1，校正 Ĝ=.5、实际中位数 1；直接翻转 Ĝ=.75、中位数未达。原事件 Ŝ=.5，与校正 Ĝ 乘积=.25，恰等于继续观察 1/4；一般逐行应有 Ŝ(t)Ĝ(t)=#(X>t)/n。全同一时点只有事件、只有删失、全无并列、行顺序置换为退化/不变性检查。

参照一，Schemper、Smith 关于生存研究随访摘要统计量及潜在随访的原文。[A note on quantifying follow-up in studies of failure time](https://pubmed.ncbi.nlm.nih.gov/8889347/)

参照二，Strawderman、Baer 区分 event/censoring at-risk processes，并在共同不连续点推导校正乘积极限。[Volterra equations and product-limit estimators](https://doi.org/10.1007/s10985-024-09623-0)

参照三，Gerds 的 prodlim 文档明确 reverse=TRUE 对原事件和删失同刻时的专门处理，可作计算复核。[prodlim package manual](https://tagteam.r-universe.dev/prodlim/doc/manual.html)

查重：定向查 reverse Kaplan、median follow、随访、反向/逆 Kaplan 无对应题。旧 KM 生存曲线目标为事件时间 T，此题对 C 的风险集、潜在随访分布、并列顺序和不可达中位数做对照。

### P01 扩展复验：单交换的精度取舍

从原双三角出发，枚举所有来自不同区组的两个槽位，只允许交换不同处理，且交换后每个区组内不重复。共 54 次合法操作。忽略区组内排序及区组顺序，结果合并成 23 个区组多重集（其中包含原多重集）。18 项承受任一区组丢失。将这 18 项按“完整设计 A−D 方差系数、单批损失下全处理对最大方差系数”聚类，4 项为 (10/11,9)，8 项为 (8/7,22/3)，6 项为 (6/5,6)。加强指定处理差与保护全体最差精度间有可量化的权衡。这项结果用 NumPy 双精度穷举再有理化，前述两个具体实例另有符号运算验证。
