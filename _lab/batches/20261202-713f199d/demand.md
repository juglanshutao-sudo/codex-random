# 20261202-713f199d 实用工具候选

以下是选题研究。需求来源能说明已有人执行这些工作。本文提出的工具、输入限制、算法和验收是研发假设。历史和同期作品的新意仍须对照主批次的共同登记。

## 1. traverse-witness｜洞穴测段重测工单

洞穴地图整理者读取 Survex 中心线测段，得到回路闭合差、可疑测段、原始行号和优先重测清单。Larry Fish 处理 Groaning Cave 的十年测量记录时，通过重复测量追查出方位反读和抄录错误。此案例支持真实工作流。[Groaning Cave 案例](https://www.fountainware.com/compass/Documents/BlunderDetection/Blunder_Detection.htm)

机制：把方位、倾角和距离转为三维向量，对每个连通分量计算一组基本回路，显示删去一段之后其余回路的解释力。新意在于给出辨认依据及无法区分的候选。参照 Survex 的指令与列映射、Compass 的粗差定位、Walls 的回路分析。[Survex 数据格式](https://survex.com/docs/manual/datafile.htm) · [Compass 粗差定位](https://www.fountainware.com/compass/HTML_Help/Project_Manager/findblunders.htm) · [Walls 使用手册](https://www.texasspeleologicalsurvey.org/software/walls/Walls_manual.pdf)

难点有两处。单条回路留下的闭合向量通常可以有多种解释。不同方向、单位、共享测段与分量又会改变统计权重。最大未知是多个真实误差并存时，人工能否从结果缩小重测范围。Python 离线支持声明的 NORMAL 字段与单位。用解析坐标构造双环、孤立桥、断开分量和单环等价候选，反置共同测段的方位；核验闭合向量、重复排序、桥段不可辨、并列保留及原文件无改动；支持子集外的指令应定位到行，避免输出貌似完整的工单。

## 2. cabrillo-reciprocity｜赛后通联双日志对账

俱乐部整理者导入各台授权提供的 Cabrillo 文件，为每条通联找到对方日志里的对应条目，输出含原始行号的人工复核表。ARRL 2020 EME 赛后报告实际记载了错误呼号和单方缺录，也说明了它们的不同成因。[ARRL 实际赛事报告](https://contests.arrl.org/ContestResults/2020/EME-2020-FinalFullResults.pdf#page=2)

机制：先用明确的互报呼号估计台站相对时间偏差，在时间、频段、模式与呼号限定下做最大基数、最小代价一对一配对，再分别说明疑似错字、交换字段不一致、未提供对方日志和歧义。参照 WWROF 的 QSO 与 X-QSO 格式、W3KM 的人工调整和 NIL 报告、CQ WW 的赛事列模板。[WWROF](https://wwrof.org/cabrillo/cabrillo-qso-data/) · [Cabrillo Evaluator](https://qsl.net/w3km/Cab_HTML_Help/CabEvaluator-Help.html) · [CQ WW 模板](https://cqww.com/cabrillo.htm)

难点是相邻两次通联时贪心抢配，以及时钟偏差与错呼号互为混淆。最大未知是稀疏交换且含重复的日志是否足以估计偏差。仅承诺所列竞赛模板，Python 标准库可运行。三份原创合成日志跨 UTC 午夜，含台钟偏移、同分钟双联、一个相近呼号、交换冲突、X-QSO 与缺交台站；用穷举小图求出的最优匹配比对结果，再交换文件及行顺序以验证歧义保留。

## 3. overlay-transplant｜EPUB 朗读版换版锚点迁移

有声电子书编辑导入同一本书的新旧 EPUB，保留配音，迁移 SMIL 中的文字锚点，得到可复核的对应表与可播放新包。DAISY 的 Tobi 实际用来将录音与书中的文字或插图同步，说明这项编辑成本的来源。改版后的自动迁移需求是据此提出的假设。[DAISY Tobi](https://daisy.org/activities/software/tobi/)

机制：沿书脊顺序解析 SMIL、正文与音频的相对 URI，用规范化文本、上下文、章节次序做序列对齐，为重复段、拆合段提供多候选。参照 EPUB 3.3 的 Media Overlays、EPUBCheck 校验以及 EPUBTest 测试书对播放场景的覆盖。[EPUB 3.3](https://www.w3.org/TR/epub-33/) · [EPUBCheck](https://www.w3.org/publishing/epubcheck/) · [EPUBTest](https://epubtest.org/test-books)

难点是嵌套 seq、多文件相对引用和复用音频片段，以及相同段落因重排产生的歧义。最大未知是移动章节时可唯一恢复的比例。条件为 Python 的 ZIP/XML 解析、可选独立 EPUBCheck 和支持媒体叠加的阅读器。手工生成改 ID、增段、移章、同句重复和拆段五组变体；验证每个映射、音频 SHA-256、原片段起止、重新打包的阅读顺序，并在阅读器抽听。

## 4. glif-correspondence｜可变字体母版轮廓对应补丁

字体设计师提交 designspace 与多套 UFO，审查指定字形的轮廓配对及起点偏移，取得局部 GLIF 补丁与中间字重 SVG。Glyphs 的插值手册有修复路径顺序和起点对应的实际操作。[Glyphs 插值手册](https://handbook.glyphsapp.com/interpolation/)

机制：为结构兼容的轮廓计算几何代价、匹配路径、闭环平移，列出等价答案。设计师可逐项确认。UFO 规定磁盘结构，fontTools 检测已有插值问题，fontmake 提供实际编译参照。[UFO 3 GLIF](https://unifiedfontobject.org/versions/ufo3/glyphs/glif/) · [fontTools interpolatable](https://fonttools.readthedocs.io/en/latest/varLib/interpolatable.html) · [fontmake](https://github.com/googlefonts/fontmake)

难点是对称字形的多解和包含曲线控制点时的合法起点；复合字形也应识别并说明支持范围。最大未知是形似部件何时足以自动选定映射。Python 实现可读取 XML，fontTools/fontmake 是可选独立验证器。原创母版分别制造置换、闭环起点轮转、节点数变化与完全对称四例；前两种恢复已知对应，后两种标出歧义或不兼容；核验两端路径几何不变、中间轮廓与金样一致、编译通过。

## 5. karaoke-warp｜跨版本卡拉 OK 时间重校

字幕作者在两版歌曲中标记对应时间点，输出更新的 ASS、受影响词句和误差报告。Karaoke Mugen 的制作指南明确讨论了视频版本之间的字幕速度转换与 ASS 修复。[Karaoke Mugen 制作指南](https://docs.karaokes.moe/contrib-guide/create-karaoke/karaoke-advanced/)

机制：由多个锚点构造分段仿射曲线，对 Dialogue 起止及音节的绝对边界逐个映射，按百分秒重建相对 k 系列标签。Aegisub 的打轴和标签文档约束行为，libass 可产出独立参考帧。[Aegisub 打轴教程](https://aegisub.org/docs/latest/karaoke_timing_tutorial/) · [Aegisub ASS Tags](https://aegisub.org/docs/latest/ass_tags/) · [libass](https://github.com/libass/libass)

难点是显式 kt 定位和累计时长混用、拐点两边的短音节舍入守恒。最大未知是带 move、t、fad 等动画的既有字幕覆盖程度，含未支持的时间标签应给出事件级提示。Python 离线运行，可选 libass 核验。制造整体平移、两段变速、跨拐点长行、显式 kt 和重复短音节；按手算边界检查误差不超过一厘秒，选取变色关键帧交叉验证，同时核验附件、样式和未选事件字节。

## 6. score-awake｜MusicXML 排练路线编译

乐队指挥和排练者从 MusicXML/MXL 生成实际演奏的小节序列、跳转原因，以及第几次演出路径落在原谱哪一小节。MuseScore 的作者手册讲解了 D.C.、D.S.、Fine 和 Coda 的记谱与播放设置。[MuseScore 跳转与标记](https://handbook.musescore.org/notation/repeats/jumps-and-markers)

机制：按小节建立带条件的控制流，追踪反复次数、房子结尾及 D.S./Coda 的启用状态。参照 MusicXML 区分回放指令和视觉标识、music21 提供小节展开映射、Verovio 提供原谱及展开谱定位。[W3C MusicXML](https://www.w3.org/2021/06/musicxml40/tutorial/midi-compatible-part/) · [music21 Expander](https://music21.org/music21docs/moduleReference/moduleRepeat.html) · [Verovio expansionmap](https://book.verovio.org/advanced-topics/expansions.html)

难点是反复/一二房与跳转的状态交互，以及多声部重复标志、同编号小节、文字孤标的来源定位。最大未知为记谱软件只导出文字时的互通程度。Python 离线解析 XML/ZIP；用四小节首尾房的期望路线 1,2,3,1,2,4 和带 D.S. al Coda 的指定五小节金样 1,2,3,4,2,3,5 校对，删除 segno 后定位该次失败的原小节，检测自循环，逐项验收双向跳转。

## 7. duplex-proof｜双面卡牌试印校准

桌游设计师用试印页的四角标记测量正反偏移，再把差异牌背、牌面和数量编排到平张；导出双面 PDF、透视叠加预检和该打印机校准档。ShuffleKit 对家用原型试印的指导提供了翻边与进纸偏差的实际情境。[ShuffleKit 家用试印](https://shufflekit.com/tutorials/print-at-home)

机制：按长/短边作格位置换，根据四角观测最小二乘拟合背面平移和小角转动，标注各角的剩余误差。参照 Boardssey 的双面/折页拼版、Cardforge 的裁切线、PnP2PDF 的专属背面和纸张支持。[Boardssey](https://learn.boardssey.com/tools/pnp-cards-layout) · [Cardforge](https://github.com/PIWEEK/cardforge) · [PnP2PDF](https://github.com/Dannoster/PnP2PDF)

难点是翻边时格位反射但图案仍须保留可读朝向，以及把可补偿的刚体误差与纸张变形分开。最大未知为同一打印机多次进纸的漂移。Python 可离线导出矢量 PDF；7 张单独牌背放入 3×3 网格，核验两种翻边下所有牌面及剩余空格，添加 1.5 mm、−0.7 mm 已知偏移后，数字标记误差应在 0.05 mm 内。实物精度须由打印机重复进纸另行测量。

## 8. tile-provisions｜MBTiles 外业覆盖核查

野外记录员导入离线底图和巡测点或矩形范围，指定几个缩放层后得到逐点可用性、缺失格、TMS 数据库行号与热图。Mergin Maps 的现场底图准备文档要求选择工作范围和缩放层。[Mergin Maps 现场底图](https://merginmaps.com/docs/gis/settingup_background_map/)

机制：将所需范围换算成半开格区间，再按 SQLite 行区间与 TMS 表或视图求差。参照 MBTiles 的行号约定、QGIS 的导出范围与层级、Martin 的结构及摘要校验。[MBTiles 1.3](https://github.com/mapbox/mbtiles-spec/blob/master/1.3/spec.md) · [QGIS 瓦片导出](https://docs.qgis.org/3.44/en/docs/user_manual/processing_algs/qgis/rastertools.html) · [Martin 校验](https://maplibre.org/martin/mbtiles-validation/)

难点是日界线、Mercator 纬度边界、TMS/XYZ 南北翻转和半开边界，以及高缩放稀疏包内避免世界尺寸的内存分配。最大未知是透明水域等制图者主动留白的范围；报告须区分数据库缺记录和读到透明瓦片的情境。Python/SQLite 离线；z=3 南北不对称包删除 XYZ(3,2,1)，应精确定位 TMS 行 6，跨 180° 矩形应仅命中两侧窄带。以两种 SQLite 布局、独立存在的全透明 PNG、无记录及大型虚拟范围验收。

批次内已知比较：主批次负责人发现 Cabrillo 在研直接冲突，ASS 卡拉 OK 与历史项目相近，这两项仅作为需求调研记录。其余题目的历史及同期登记以负责人的最新核对为准。
