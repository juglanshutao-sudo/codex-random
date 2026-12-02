# P11–P16 定向前研

核对范围为本地作品目录 `/workspace/lab-dec02/_lab/catalog/README.md`（1,183 条）及 `/workspace/lab-register-2a9598/registry` 内当时同步的登记。以下是候选设计及前置检验方案。

## P11 · 双人分物

最接近的旧作 `vessel-divvy--c792--p13` 分配不可分物并验证 EF1。登记 `20261201-2cf221aeab/P03` 处理逐期配额舍入。新题的核心是双人各自报满 100 个价值点，分物后按边际交换比排序，直至双方按各自报价取得等值，至多分割一项。建议公开完整移动顺序与打平规则，使用有理数比较，报告每个人对两份分配的估值。对方为零的比值作为无穷；双方估零的物品另定固定归属。NYU 边界算例中 A=[6,67,27]，B=[5,34,61]，先从 A 转出整项一，再转第二项的 1/101，双方终值 6700/101。不要承诺如实报价为占优策略。[NYU 教学实例](https://pages.nyu.edu/adjustedwinner/awProcedure.htm) · [Brams、Taylor 原著](https://www.cambridge.org/core/books/fair-division/108C15111851C77A416C72F4370DCA8A) · [Aziz 等对性质与策略的分析](https://ijcai.org/proceedings/2015/70)

## P12 · 实验序列文字游戏

目录近邻 `wick-press--4326--p16` 猜固定密码，`palace-parcel--fen--p16` 排除固定地址。新作让实验直接改变后续实验的上下文。玩家选牌并观测接受/拒绝，主线取已接受牌，拒绝挂在相应的前驱；在有限实验次数内用可无歧义解析的规则词汇提交假说。可选择提交后立即由裁判在等价类上检验，并把错误假说的可达反例写进案卷。终验演完胜败两局，检验同一牌换前驱后判断变化，以及失败尝试不推进主线。建议预先剔除游戏状态空间内不可区分的规则。[Dietterich 的 Eleusis 布局与规则诱导](https://cdn.aaai.org/AAAI/1980/AAAI80-061.pdf) · [Berry 的新 Eleusis 假说与实验矩阵](https://ijcai.org/proceedings/1981/201) · [Looney Labs 的 Zendo 规则](https://www.looneylabs.com/games/zendo)

## P13 · 双轨越过交点的押步游戏

`20261201-789b5e3a/P15` 采用无放回抽袋、押注与止盈；`salt-cairn--68f0cdf3--p11` 采用逐骰入池、蒸发及精确配方。候选的增量是共同交点处两条路线相互牵制。独立骰可选择推进轨道，轨道未保护的一段可能跨过交点滑落并带动另一轨；停手固定锚点，下一轮从已固定位置开始。设计时需明确定义跨点方向、滑落长度、锚点优先级及连锁何时停止。验证固定种子下同一骰面分支真的影响局势、可预判的终局，以及每步回放复现。原始配对与撤回来自 Can't Stop；K2 是路线与风险的参照；Incan Gold 是现金退出的参照，交点连锁为新作之设计。[Can't Stop 初版规则](https://www.goblins.net/files/downloads/Can%20stop%20Eng.pdf) · [K2 出版社](https://www.rebelstudio.eu/games/k2-382.html) · [Incan Gold 出版社](https://www.eagle-gryphon.com/products/incan-gold-2018)

## P14 · 永远加速的三章原创节奏作品

历史已有 `endless-stair-score--d87c50--p11` 的持续移调、八度分层和音高包络。新作限定在节奏速度轴，使用稳定音高的原创音色，叠加倍速节奏层并在循环边界换层。三章应各有能听出的节奏动机与叙事节奏，交付连续音频、带秒数的谱面和分层事件表。实测瞬时起音间隔、层级换位、边界幅度变化与最大样本，保留独立聆听记录以说明感知；数值无法自行证实错觉。若只实现持续音高曲线则与旧作直接冲突。[Stowell 的永续加速事件调度](https://quod.lib.umich.edu/cgi/p/pod/dod-idx/scheduling-and-composing-with-risset-eternal-accelerando.pdf?c=icmc%3Bidno%3Dbbp2372.2011.096%3Bformat%3Dpdf) · [Risset 对音高及节奏悖论的论文](https://pubmed.ncbi.nlm.nih.gov/3760341/) · [Shepard 的循环音高研究，界定旧题](https://doi.org/10.1121/1.1919362)

## P15 · 骑马订书口爬移校样

历史及登记 `gather-proof--c345--p06` 检查手帖页位与套叠回读。新作从纸厚/折样实测书口偏移得到每张的版心补偿，用带物理尺寸的矢量校样印出未补偿/补偿标尺；封面为基准，左右相反、都朝书脊。记录纸厚估算与实测标定的单位；每套单独重启补偿。纸厂或设备的跨页量与单边量可能不同，界面直接写明。以 Adobe 手册例作第二套测试：4 张、跨页 24 pt，每个单页位移应为 0、4、8、12 pt；换纸、单张、页边距不足、左右镜像、多套归零都应有实际结果。数字证据为独立读出导出文件坐标；实际折样与数字计算应分别记录。[Adobe 给定数值算例](https://helpx.adobe.com/indesign/desktop/print/print-booklets/adjust-creep-settings-in-booklets.html) · [Kodak 的制折样与书口量测方法](https://workflowhelp.kodak.com/display/PREPS11/Shingling%2Bthe%2Bpage%2Bimages%2Bfor%2Bcreep%2Bcompensation) · [Fiery 手册](https://help.fiery.com/FD.bookletmaker/7.x/en-us/GUID-E311710D-EEBE-409B-8504-DA4FDB151BAC.html)

## P16 · 具名轴张量缩并解释器

近邻 `adjoint-tape--deda--p14` 做逆序求导与广播归约。新题是一套有明确定义的显式输出表达式，直接执行多因子缩并，允许观察不同路径的乘、加与所产生的元素数。先写清支持的范围，建议覆盖转置、标量、同因子的重复轴、跨三因子共享轴；额外因子仍使用的轴不能提前消掉。多维全索引枚举或独立 NumPy 核验整数小例，包括不同路径同值但代价极不相同的链乘。不把估计 FLOPs 当运行耗时，也应界定“最大单个中间张量”和“同时在内存中的张量”两种量。[NumPy einsum 语义](https://numpy.org/doc/stable/reference/generated/numpy.einsum.html) · [NumPy 缩并路径](https://numpy.org/doc/stable/reference/generated/numpy.einsum_path.html) · [opt_einsum 路径及最大中间结果](https://optimized-einsum.readthedocs.io/en/stable/path_finding.html)

## 储备候选

- 声音艺术《房间在转》。双转子扬声器的高频号角和低频鼓体以不同惯性提速，两声道相关的距离延迟与指向性增益进入配器。创作三章完整乐谱，附静止干声、最终声场、标注速度切换的时间线。独立测量零转速对照、实际左右差异及冲激时间。检索转子音箱、Leslie、多普勒及旋转号角未见同核。[Hammond 设备手册](https://hammondorganco.com/wp-content/uploads/2011/03/Leslie2101manual.pdf) · [移动声源建模论文](https://link.springer.com/article/10.1155/2008/849696) · [Apple 的音箱说明](https://support.apple.com/guide/logicpro/the-leslie-cabinet-lgsia12de33/mac)
- 创作工具《扇品尺》。为制琴者把首末弦长、中性品和指板锥度转换成逐品交点与足尺指板加工图。输出纸面定标长度，核对第12品、第24品的剩余弦长，核对指定中性品相对中心线垂直，观察等弦长极限。注明理论品位的适用范围，模板不处理琴桥琴弦补偿。检索弦长、扇品、指板、品丝及 fretboard 未见相同制图机制。[FretFind2D 计算工具](https://www.ekips.org/tools/guitar/fretfind2d/) · [StewMac 品位尺](https://www.stewmac.com/fretcalculator/) · [Strandberg 多弦长指板](https://strandbergguitars.com/en-GB/magazine/multi-scale-guitars)
