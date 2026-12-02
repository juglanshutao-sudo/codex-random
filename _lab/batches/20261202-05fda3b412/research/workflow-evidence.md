# 实用 CLI 提案调研，批次 20261202-05fda3b412

以下 P05 至 P10 六项为本轮提案，文末另附初选备选。六项内容为提案和未来的验收办法。已查阅链接所示制作、研究、使用资料与参照产品，尚未运行实现或实物试验。

## P05 定向越野赛后逐点打卡判读

**实际需求。** 澳大利亚首都地区定向协会的赛事现场手册列出了同组 Sprint A/B 线路自动分配失败、计时员必须改配的实例。埃德蒙顿俱乐部给出具体反例：指定顺序为 31、45、32 时，夹打 65 仍然可以按顺序完成；只打出 31、32、45 时则不能满足顺序。这是裁判核查错打和申诉的工作。[Orienteering ACT 现场指南](https://act.orienteering.asn.au/resources/event-management/metro-twilight-computer-operation-manager-guide/) · [Edmonton 例题](https://www.orienteer.ab.ca/skills-and-techniques/how-to-use-sportident/)

**输入、机制与产物。** 输入依原顺序导出的 SI 卡打点记录、卡次及比赛日、IOF CourseData XML 或等价线路表、组别与已指派线路。给每次必访独立的“线路位置”标识，即使站码相同也分开。用有序序列匹配把每条原始记录至多消费一次，回溯所有同分的最佳配对，输出逐点通过证据、实打记录行号、额外打点、未满足的站位、可疑乱序证据和待裁判决定项。对已知指派只按指派判读；其他线路列为分配错误的复核提示。对未知线路显示全部并列候选。

**两处难点。** ① 站码重复、回站补打和随意增加的打点会造成多个同样正确的逐点映射；额外站码的存在本身不足以认定犯规。② 同一组有多套分叉赛道，删除一个关键打点后 A/B 可能等距；未经解释的设备替换、无序积分赛或手工补证必须带赛制或裁判记录，不能擅自给出唯一结论。

**未知与验收。** 部分导出已丢弃无关打点或只保留配好后的分段时间，这类数据无法复原完整轨迹；需在输入级标记。用 Edmonton 的两例和自造复访线路 31、45、31、32 测试，若只打过一次 31 必须缺一访，且该打点只消费一次。另做补打成功、A/B 同样匹配、同卡多趟、午夜顺序与设备备用码样本；用公开 IOF XML 模式验结构，MeOS 做独立判读对照，输出保留原始事件与裁判附注。[IOF 数据模式](https://github.com/international-orienteering-federation/datastandard-v3/blob/master/IOF.xsd)

**三个参照。** (1) MeOS 展示卡号、线路匹配、额外打点及人工改判注释，可参照裁判可见的证据粒度。 (2) SPORTident Orienteering App 能用已知线路的准确站码匹配自动分配，未能准确匹配时安排人工分配。 (3) SI Simple 可赛后从下载站恢复结果，按打点推测路线并导入线路 XML，贴近离线复核场景。[MeOS 卡片判读](https://melin.nu/meos/en/show.php?base=4619&id=4612) · [SPORTident App](https://docs.sportident.com/products/software/orienteering-app) · [SI Simple](https://sourceforge.net/projects/sisimple/files/Documentation/LightweightSI.pdf/download?use_mirror=superb-sea2)

## P06 用工作室实测色卡求孔版印刷双色分版

**实际需求。** 马里兰艺术学院工作室要求每种墨单交灰阶版，拒收尚未分色的彩稿。新墨西哥大学印刷实验室解释了半透明墨叠印后受纸色、墨量、墨序影响。这给经常在同一台机器上重印画册的制版师带来具体问题：色彩接近的配方在换纸后能否保留，哪部分难以还原。[MICA 交件要求](https://www.mica.edu/campus-life-and-resources/places-and-spaces/maker-spaces-fabrication-studios/printmaking-studio/risograph-file-prep/) · [UNM 印刷指南](https://artslab.unm.edu/research/risograph/)

**输入、机制与产物。** 输入带颜色描述的图稿、实际使用的两种墨与纸张、同墨序印制的已知覆盖率网格，以及测得的 Lab 色值 CSV。拟合“两个覆盖率 → 实测颜色”的前向查找表，在用户给定的总墨量限制下逆求每个色像素的覆盖率，用相邻像素和最小总墨量择优。生成两张方向、边界、分辨率一致的灰阶版，实测条件下的软打样、色差热图和超出可达色域的图例。首版限双色，可打印自己的校准格。

**两处难点。** ① 墨的叠印顺序、纸张与色卡测量照明必须一一绑定，荧光墨的仪器读数与人眼也可能不同。② 两种比例可能逼近同一颜色，逐像素取近邻会产生颗粒或断层；受限插值与连续性约束需要在平滑和轮廓清晰度之间实测取舍。

**未知与验收。** 分光测色仪或经校准的扫描数据能否由目标工作室长期取得，是首要采用门槛。用数学合成网格检查边界、覆盖率极性及总墨量，然后在同纸同墨同印序条件下留出未参与拟合的色块。将成品对留出色块的 CIEDE2000 中位数和第 95 百分位，与同稿的通用分版及重复印样自身差异一起报告。复核纸白、单墨满版和叠色边界的灰度；物理收益需实印验证。

**三个参照。** (1) Spectrolite 的调色板按墨生成逐色单版，支持加入 ICC，UNM 工作室实际将其用于出片。 (2) Color Library 的专色配置文件可把普通 RGB/CMYK 图转换成二至五种专墨，对比有配置文件时的制作流程。 (3) p5.riso 给出提取原图颜色通道、分配给各墨、导出版图的可复现双色基线。[Spectrolite 调色板](https://spectrolite.app/how-to/using-spectrolite/app-tour/palettes) · [Color Library](https://colorlibrary.ch/how-to-install/) · [p5.riso 分色例](https://github.com/antiboredom/p5.riso/blob/master/tutorials/color-separation.md)

## P07 砂锥法现场密度的校准与逐孔复算

**实际需求。** 现场试验员测填土的原位干密度时，量筒标定、漏斗和基板修正砂量、挖出湿土和含水率来自不同称量。菲律宾公共工程与公路部公开的双页工作单把这些输入、孔体积、湿干密度和击实对照编号放在不同区块；南达科他州交通厅的 DOT-41 提供有数值的粒料与路堤土示例。遗漏一次锥体修正会同时影响该批所有测点。[DPWH 双页工作单，第 25–26 页](https://www.dpwh.gov.ph/dpwh/sites/default/files/issuances/do_086_s2025.pdf#page=25) · [SDDOT SD 105，图 1、2](https://dot.sd.gov/media/23qptrdf/2024-sddot-materials-manual.pdf#page=176)

**输入、机制与产物。** 输入砂批、锥和基板编号、试验日期、校准容器体积、空板放砂与向校准容器放砂的前后质量、每孔放砂前后质量、挖出湿土净质量以及含水率的盒皮/湿重/干重。按砂批和器具绑定校准。以空板放砂差 C 扣除漏斗与基板的砂，用（校准放砂差 − C）/容器体积求砂堆密度，再用（现场放砂差 − C）/砂堆密度求孔体积。用每孔湿土质量除孔体积得湿密度，再除以 1+w 得干密度，w 为以干土为基的含水质量比。输出逐孔计算单、重复标定离散程度、原始称量与校准版本；若另给对应最大干密度，可算压实度。

**两处难点。** ① 同一锥体换基板或砂批、两次上载标定时间重叠，会出现看似皆可用的校准。必须根据现场记录选定具体组合并固定历史版本。② 容器加水标定可能需要按水温换算体积；单位、容器皮重、湿基/干基百分比和超粒径样品修正各有条件，任何零或负净砂量均不能继续作除法。未满足该方法适用条件的测点标记复核。

**未知与验收。** 纸面数据无法证明孔壁稳定或取出的含水样能代表整孔。使用 SD 105 图 1 的 2204846 号案例：砂密度 96.4 lb/ft³，开始 16.96 lb，余砂 5.35 lb，漏斗修正 3.66 lb，湿土 11.98 lb，表载含水率 8.8%；按记录精度对照表载孔体积 0.0825 ft³、湿密度 145.2 lb/ft³、干密度 133.5 lb/ft³，注明原表中间量舍入。再以图 2 独立案例交叉验证。在合成批次制造缺皮重、选错砂批、负孔体积、更新校准及英制/SI 等价输入；应只影响对应孔，无法匹配时保留原始记录。所需资源为称量工作表、含水率小样记录、砂批及器具校准表。[SDDOT 公开工作样本](https://dot.sd.gov/media/23qptrdf/2024-sddot-materials-manual.pdf#page=176)

**三个参照。** (1) QESTLab 分开录入器具校准、灌注砂密度和试孔测量，可关联独立含水试验。 (2) Agile Frameworks 以砂锥 ID、校准方法、砂种记录定义器具，文档说明更新部分校准参数时保留既有测试值。 (3) Pavement Interactive 的计算器可由标定砂质量与容积反算砂堆密度，再计算干密度、压实度和有条件的超粒径修正，可作独立数值对照。[QESTLab](https://spectraqest.atlassian.net/wiki/spaces/QPD58/pages/3780043051/QESTLab%2BSand%2BReplacement%2BTests) · [Agile Frameworks](https://agileframeworks.atlassian.net/wiki/spaces/Help01/pages/139629649) · [Pavement Interactive](https://pavementinteractive.org/tools/soil-field-density/)

## P08 为有限踏板的织机编译逐梭提综序列

**实际需求。** Handwoven 编辑记录过为织一条披肩而中途改绑六次的经历。很多花样所需的综框数与织机相符，独立踏板却不够。升综式织机可将两个踏板同时踩下合成某梭所需的提综动作，织工需要兼顾能否织、脚是否够得到以及常用动作是否顺手。[织工的现场案例](https://handwovenmagazine.com/how-to-adjust-a-tie-up-for-your-loom/)

**输入、机制与产物。** 输入 WIF 的穿综、逐梭提综或原绑综与踩法，另给可用踏板数、每梭允许单踩或双踩、允许的同时踩踏板对。把每个梭口表示成综框集合，寻找一组踏板绑法，使每梭由一或两个允许的踏板集合并集准确复原；对可行绑法按全稿双踩频次及换脚移动择优。输出绑绳表、逐梭脚谱、等效 WIF 和穿综后的逐格一致性证明。

**两处难点。** ① 求出最少踏板和求出最易踩的脚谱不同，解空间随综框数增长；需区分“证实无解”和“在给定搜索预算内尚未找到”。② 上升梭口并集的机械假设对下降梭口和上下双向牵引的织机并不通用；花样朝向、升降标记与两脚跨度需显式读取。

**未知与验收。** 个人舒适脚距和双踩偏好只能由织工提供。用 Tim 的 14 踏板变 10 踏板示例复核每一梭，穷举小型 4 框题对比最优与无解。再加入必须同时踩相距过远的反例，以及同图不同穿综的情形。使用独立 WIF 解析生成两张交织图逐格比较，并由织工按给出的脚谱空踏一个花样周期。[可手验的 14 转 10 例](https://www.cs.earlham.edu/~timm/treadle/example3.html)

**三个参照。** (1) Tim’s Treadle Reducer 给出精简绑法及原踏板到单踏或双踏的置换表。 (2) Quickdraw 支持 liftplan 与 tie-up 双向转换、双踏板精简和重新生成脚谱。 (3) weaveDraft 独立读取 WIF 的两种结构，恢复交织图，适合查验布面等价。[Tim’s Reducer](https://www.cs.earlham.edu/~timm/treadle/example3.html) · [Quickdraw](https://www.quickdrawweaving.com/QuickdrawControlsHierarchy.htm) · [weaveDraft](https://cloud.r-project.org/web/packages/weaveDraft/refman/weaveDraft.html)

## P09 对断链桩号与双轮迹复核路面平整度

**实际需求。** 印第安纳州交通部门的操作指南同时要求整段平整度和局部颠簸评估；其中一项按 25 英尺滑动基长查找局部粗糙处。里程跳号、施工区间跨越采集文件或轮迹缺测时，一段看似合理的平均值可能对应错误桩号。部门的要求和数值均只属该份指南，可作可复核的真实情境。[INDOT IRI 现场指南](https://www.in.gov/dA/dbebce1cab/_IRI-Field-Guide_ProVAL-4.0_Final_10-25-24.pdf?language_id=1#page=6)

**输入、机制与产物。** 输入按采集距离记录的左右纵断面 CSV、标高与里程单位、施工桩号换算表、排除区间与项目给定窗口。各轮迹独立按 IRI 的标准四分之一车模型计算悬架行程并按行驶距离累加，再映射到项目桩号，输出分段左右 IRI、双轮平均、短窗峰值、原始点位范围和缺测范围。设计上将桩号跳变与真实采集断档分开，只在连续采集范围内传播模拟状态。

**两处难点。** ① 双轮先平均高程再模拟将得到不同指标；距离单位、前置平滑、起始条件和重采样均会造成系统误差。② 里程重号、方向相反、排除区间和实物缺段不能同作“起算点”；需记录何处只排除统计，何处重建模型状态及所需前导距离，短段标明有效覆盖。

**未知与验收。** 以项目约定确定断链表、初始化方式、排除区间和单边缺测处理，现场记录不全时保留未能定位的段。用水平线、已知幅度连续正弦、双侧相反起伏、插入单个突起和里程重号做解析或变形测试。对齐单位、起点、滤波和窗口，用公开研究代码与 ProVAL 独立比对每条轮迹的值，再对照 INDOT 样例设置复核短窗报告。一次连续运行与按文件切段后恢复状态应给出相同累计行程。[FHWA 双轮迹方法](https://www.fhwa.dot.gov/publications/research/infrastructure/pavements/ltpp/16072/003.cfm) · [论文配套实现](https://github.com/michalsorel/iri/blob/master/README.md)

**三个参照。** (1) ProVAL 能在整段、固定段和连续窗口报告 IRI，另有 Smoothness Assurance 模块。 (2) UMTRI RoadRuf 可算 IRI、画纵断面、粗糙度沿程分布和功率谱，FHWA 有独立使用记录。 (3) Šroubek 等研究作者的 IRI 实现提供 MATLAB、Python 与 CLI，可显式设置分段起点、滑步及 0.25 米平滑，便于逐项复算。[ProVAL](https://www.roadprofile.com/software-overview/proval-software/) · [RoadRuf 使用记录](https://www.fhwa.dot.gov/publications/research/infrastructure/pavements/ltpp/05054/chapt4.cfm) · [研究代码](https://github.com/michalsorel/iri/blob/master/README.md)

## P10 掩星多站弦投影与阴性观测可行轮廓

**实际需求。** IOTA 的观测手册要求记录星光消失与再现的时刻，也接受能确认目标未消失的阴性观测；教程展示一条阴性弦怎样限定天体轮廓的一侧。协调员汇编多个站的上报资料时，需要区分“在该处连续可观测而未遮挡”和“该时段云遮、读出或未开机”。[IOTA 观察者教材，第 2 页](https://occultations.org/documents/OccultationObservingPrimer.pdf#page=2)

**输入、机制与产物。** 输入事件恒星位置、参考星历及时间尺度，各站大地经纬高、阳性接触时刻与不确定度，阴性站的有效曝光窗口及观察质量。投影各站在事件时刻到天空切平面的轨迹，将接触时间误差转换为空间方向误差。先用阳性端点求可行椭圆集合，再按足以检测遮挡的阴性曝光窗口排除冲突模型。输出各站弦端点和置信带、被各站排除的模型比例、剩余轮廓包络及绘图。

**两处难点。** ① 坐标历元、地球自转、UTC/星历时尺度和相机延迟会共同移动弦端点；单站系统时间偏移应单列，避免拟合把它解释成扁率。② 单弦或近乎平行且覆盖狭窄时多个形状均能解释观测；阴性约束须保留真实读出空窗与最小可检信号长度，以免不完整观测虚假排除椭圆。

**未知与验收。** 对站点授时、正负报告可信度、遮挡物真实非椭圆形态均不直接作推断，输入若不足就给可行边界/不可约束参数并说明所用模型。先合成已知椭圆、离散曝光及带时间偏移的站点，核对穿越落入读出空窗时模型仍被保留。再用 SORA 教程的公开多站情形核对弦投影、坐标符号与阴性剔除结果，按站留一检验几何解的稳定性。准备可固定版本的星历与地球定向资源，报告依赖版本及授时假设。[SORA 公开多站教程](https://sora.readthedocs.io/latest/guidelines/occultation.html)

**三个参照。** (1) PyOTE 将单站光变曲线转换为消失、再现时间和误差条，是多站汇总的上游。 (2) SORA 将站点时间变为天空平面坐标、拟合椭圆并按实际曝光窗口过滤阴性弦，是数值基准。 (3) Occult 保存多站接触与椭圆拟合记录，格式明确区分只能做天体测量、可定大小、可拟合形状等质量类别，可作交付参照。[PyOTE](https://pypi.org/project/pyote/) · [SORA](https://sora.readthedocs.io/latest/guidelines/occultation.html) · [Occult 观测格式](https://occultations.org/sw/occult/FileFormat%20AsteroidObservations.htm)

## 备选 A 有声 EPUB 改版后的逐句重挂

**实际需求。** DAISY 的制作人员在 Tobi 按章节修改已有 EPUB 的媒体叠层。真人朗读所对应的文字由 XHTML 文件和元素 ID 标识，编辑拆章、重排标签或更换 ID 后，工作者需要逐一核实朗读指向。DAISY 的修改教程、W3C 的同步模型和 Apple 的逐句例子可分别印证真实编辑工作、技术依赖及用户看到的行为。把两版自动比对是本提案的推论。[DAISY 工作流程](https://daisy.org/guidance/info-help/guidance-training/daisy-tools/tobi-creating-or-modifying-epub-media-overlays/) · [W3C EPUB 3.3 媒体叠层](https://www.w3.org/TR/epub-33/#sec-media-overlays) · [Apple 样例](https://help.apple.com/itc/booksassetguide/en.lproj/itcf373ff8f8.html)

**输入、机制与产物。** 输入含原始 SMIL 的旧 EPUB、已修订的 EPUB 和选定章序。先为旧音段提取实际文本、父节点上下文、邻句及播放顺序，再在新版正文中先找唯一全文相等的句段，随后在连续范围内做有序匹配。支持同句被标记拆开、正文跨文件移动。输出可直接验读的新版 EPUB、逐段对应 TSV、需要重录或选择落点的清单。证据不足的音段保存在复核资料中，编辑能依据旧文、候选新文与音频位置做决定。

**两处难点。** ① 同一句反复出现、脚注顺序可能有意偏离章节 DOM 顺序，局部文本相等不足以认定落点，需交叉核对前后音段与 EPUB 语义。② 封包内相对路径、百分号和 ID 编码、OPF manifest 绑定、每章 SMIL 时长相互依赖；文本片段一旦改词，就要注明是否需要重录，原时长不能证明新版朗读正确。

**未知与验收。** 无法从标点确定改写后的读音是否相同，也不能从文件推断编辑故意改变了旁白顺序。先以 W3C 样书《Moby Dick》有媒体叠层的前两章，分别制造 ID 变更、拆章、重复句、新增句和删句。核对纯结构修订的音频内容散列与每条 clipBegin/clipEnd，要求保留的每条目标都存在、每个歧义均可人工处理，再经 EPUBCheck 和 Thorium 试听首尾及章界。[公开样书](https://idpf.github.io/epub3-samples/30/samples.html)

**三个参照。** (1) Tobi 可把 EPUB 分解为章节子项目，修改录音与媒体叠层，参考它的章节编辑粒度。 (2) EPUBCheck 提供原生命令行规范校验，作为输出文件结构验收。 (3) Thorium 从 SMIL 动态解析朗读导航，其实现笔记包含 Moby Dick 的章节路径与文字锚点，可作消费端交叉核对。[Tobi](https://daisy.org/guidance/info-help/guidance-training/daisy-tools/tobi-creating-or-modifying-epub-media-overlays/) · [EPUBCheck](https://www.w3.org/publishing/epubcheck/) · [Thorium 实现笔记](https://github.com/edrlab/thorium-reader/wiki/Implementation-notes%3A-EPUB3-Media-Overlays%2C-Readium-WebPub-Manifest-and-W3C-%22Sync-Narration%22)

## 备选 B 年轮漏轮和伪轮的复测位置

**实际需求。** 林学或考古实验室用显微镜复核疑似错年的树芯。大学教学样例展示了局部缺失的年轮和同一年的伪轮；OpenDendro 的演示以实际年轮宽度文件模拟了错位，一次错误会让它内侧的整个序列偏一年。实验员最需要知道回到样芯的哪两个量测刻度之间复查。[亚利桑那大学树芯例](https://sheppard.ltrr.arizona.edu/SkeletonPlot/RingStructure.htm) · [OpenDendro 交叉定年演示](https://opendendro.github.io/dplPy/examples/crossdating_demonstration/)

**输入、机制与产物。** 输入同地树芯的年轮宽度 RWL、候选序列的树芯编号及一个已定年份端点。用其余样芯建参考序列，重叠窗检验局部滞后，再在可疑窗内逐个比较“现有读数顺序”“在两读数间留出缺年”“把相邻两条测宽合计为同年”的局部模型，惩罚不必要编辑。输出候选序位、相邻年号、两侧相关变化、参考样芯数量、复查排序及折线对照页。

**两处难点。** ① 同树多芯与目标芯高度关联，宜提供留一树选项并标示参考样本深度；低信号、拼接趋势或气候共变也会造成伪峰。② 伪轮的两段宽度应合并，而已记录的零宽缺轮与缺测值语义不同。短序列、多解与紧邻的两处错误需要明示可识别范围。

**未知与验收。** 错位证据不能单独决定样木确有假轮或漏轮。按站点或样树留出真实序列，随机删去一条或将一条宽度拆成守恒两段，记录前几名覆盖真实刻度的频率、日期误差、正常样本误报和弃判率。加入低信号、明确零宽与断测反例；人工显微记录才用于独立真实标签。NOAA ITRDB 有原始宽度和站点年表，dplPy 文档提供可命名的 RWL 示例。[NOAA ITRDB](https://www.ncei.noaa.gov/products/paleoclimatology/tree-ring) · [公开 RWL 演示](https://opendendro.github.io/dplPy/examples/crossdating_demonstration/)

**三个参照。** (1) dplR 的 ccf.series.rwl 对一条树芯与主年表做分窗多滞后相关，支持去趋势与预白化。 (2) Tellervo 提供五种交叉定年判别与叠图，说明要让人工比较不同时间偏移。 (3) COFECHA 用于复核交叉定年和量测质量，教程明确指出最终判断属研究者。[dplR](https://search.r-project.org/CRAN/refmans/dplR/html/ccf.series.rwl.html) · [Tellervo 用户手册第 74 页](https://tellervo.org/assets/tellervo-manual.pdf#page=74) · [COFECHA 实务教程](https://www.frames.gov/catalog/65622)
