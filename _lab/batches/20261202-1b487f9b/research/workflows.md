# C 类工作流候选研究 · P05～P08

以下改善是可观察的验收条件。没有访谈或计时数据。检索范围包括本批提供的 GitHub 历史目录和协调登记文本，在外部使用产品手册、标准、作者仓库、机构数据出版物。三个原题与历史交付重合，DCP 在本轮协调中又发现新近邻。

## 暂缓：数字电影分卷播放窗口（本轮协调新增 7cefd08fc5-P07 近邻）

- 用户、任务与证据。数字电影母版交付员和影院放映技术员收到分卷 DCP 时，要在排映前定位可能妨碍播放的卷。DCP-o-matic 的交付验证手册明确区分可能阻止播放的问题与规范提示。制作侧可截用同一轨文件的不同时段，只看素材总长会把修剪后的卷时长算错。[验证手册](https://www.dcpomatic.com/manual/html/ch19.html) [SMPTE ST 429-7 §8.1](https://pub.smpte.org/latest/st429-7/st0429-7-2006.pdf#page=15)
- 核心动作与可观察改善。载入 SMPTE 二维 MainPicture/MainSound CPL，把每个资产的 EntryPoint（省略按 0）、Duration（省略按 IntrinsicDuration−EntryPoint）、各自 EditRate 计算为源区间和精确有理秒，再按 ReelList 顺序生成连续组成时间轴。在第一处失配显示卷、资产 UUID、声画差的秒数/画面编辑单元、越界字段，可比较人工从 XML 复核同一处失配是否得到一致值。
- 三个参照。DCP-o-matic Verifier 对整包做交付告警；ClairMeta 分别提供 probe/check 并列文件结构与一致性检查；dcp_inspect 报告实际选取的卷窗口，时间轴无效时不给估计总长。候选的制作交接表按卷记录可复算的原始字段、来源、精确差和已知/未知范围。[DCP-o-matic](https://www.dcpomatic.com/manual/html/ch19.html) [ClairMeta](https://github.com/ClairMeta/ClairMeta) [dcp_inspect](https://github.com/wolfgangw/backports)
- 两处难点。一是可选入口、时长和越界约束。二是多卷拼接中编辑单元与声轨采样概念不同，须先按各自 EditRate 换算，再单列 profile 对速率产生的限制。不同 EditRate 的数学一致性不得泛化成 DCP 合规性。[ST 429-2 操作约束](https://doc.smpte-doc.org/st429-2-private/main/)
- 不确定性、验证、成立条件。CPL 只提供声明，缺少 MXF 时无法验证真实音画同步或素材可播放性。人工夹具用两卷整秒样例、第二卷声轨短一编辑单元、入口非零/时长省略、独立素材帧数不足。用分数手算和 dcp_inspect 在完整有效样本上的时长交叉核对。首版支持明确命名空间的 2D SMPTE CPL，拒绝超出范围的解释。历史相近项目 plate-key 核查扫描胶片编号，reel-reconnect 核对剪辑素材候选，均未从影院 CPL 计算各卷有效选段。

## P05 NIfTI-1 影像头双坐标几何核对

- 用户、任务与证据。神经影像研究数据管理员在接收或转换研究影像时核对体素如何落入扫描仪或对齐后的坐标空间。FSL 的方向说明要求从头部空间信息和已知方位核查影像；标准允许 qform/sform 指向用途不同的空间，同一头部里的坐标不同有合法原因。报告按 code 的含义呈现而不会承诺找出正确的医学方位。[FSL 方向核验](https://fsl.fmrib.ox.ac.uk/fsl/docs/other/orientation.html) [NIfTI 建议用法](https://nifti.nimh.nih.gov/nifti-1/documentation/nifti1fields/nifti1fields_pages/qsform_usage.html)
- 核心动作与可观察改善。只读 .nii/.nii.gz 单文件 NIfTI-1 头；从四元数、pixdim、qfac 与 offset 重建 qform，从 srow 还原 sform。报告分别显示有效 code、手性和单位，把八个体素**中心**角点（每轴 0 或 n−1）映射到双空间。两个有效且单位已知时给最大数值差、见证角点与两组坐标；均为共同声明空间才解释为几何差，空间语义不同则标注为跨空间数值比较。用户可追到预设平移夹具的明确角点坐标和尺寸，检测左右手性不一致。
- 三个参照。NiBabel 独立访问两个 affine，并另外定义加载器选择 affine 的优先级；FSL 的 fslhd 与 fslorient 用于读取头字段和方向；AFNI 演示根据 code 区分扫描仪、对齐及模板空间。[NiBabel](https://nipy.org/nibabel/nifti_images.html) [FSL](https://fsl.fmrib.ox.ac.uk/fsl/docs/utilities/fslutils.html) [AFNI](https://afni.nimh.nih.gov/pub/dist/doc/htmldoc/nifti/qsform_code.html)
- 两处难点。一是 qfac、四元数旋转、非等距体素与端序会共同影响手性和尺度。二是 code 为零、未知单位和不同空间标签各有语义，不能借用软件自动选择的 affine 掩盖缺失的原始声明。
- 不确定性、验证、成立条件。没有体表标记或外部空间参照时无法确定哪种定位符合实际，也无法以同一 code 保证两个文件为同一参考系。仅限文件元数据。手算一组 x/y 各移 3/4 mm 的样本，最大数值差 5 mm；另核验 qfac 翻转、单边 code 为零、空间标签不同、等物理量的 mm/µm、压缩/未压缩。与独立 NiBabel 逐点比对，并用 FSL 读回原始字段。历史 Frame Relay 从裁切转移 FITS 的 WCS，Raster Footfall 求二维栅格边框，本题检查同一三维头的四元数与一般仿射，并单列空间标签。

## P06 字体彩色图层与调色条目引用

- 用户、任务与证据。彩色字体设计师发布替代配色前，需要回答改动某个色槽会影响哪些字形。Glyphs 的实际制作教程要求为图层选 palette index，再导出 CPAL/COLR；应用能换 palette，颜色的数值与位置是两种不同的标识。[Glyphs 制作教程](https://glyphsapp.com/learn/creating-a-microsoft-color-font) [Microsoft COLR](https://learn.microsoft.com/en-us/typography/opentype/spec/colr) [Microsoft CPAL](https://learn.microsoft.com/en-us/typography/opentype/spec/cpal)
- 核心动作与可观察改善。给定 TTF/OTF，沿 COLR v0 base glyph 的图层区间读取层 glyph ID 与 palette index，然后跨 CPAL 的各个 palette 解析同一槽位。输出逐基字／层／槽／各配色 RGBA 的正向证据和按槽反查的受影响字形；0xFFFF 单列应用前景；只在支持的表范围内称为“v0 图层未引用”。以改一槽能否正确列出全部共享该槽的基字、能否识别同 RGB 的另一槽不受影响为衡量。
- 三个参照。Glyphs 管理色层和多个调色方案；FreeType 的 FT_Get_Color_Glyph_Layer 按渲染次序返回层字形和 color index；fontTools colorLib 能分别构建 COLR/CPAL 供工具链使用或制作独立测试字体。[Glyphs](https://handbook.glyphsapp.com/color-fonts/colr-cpal/) [FreeType](https://freetype.org/freetype2/docs/reference/ft2-layer_management.html) [fontTools](https://fonttools.readthedocs.io/en/stable/colorLib/index.html)
- 两处难点。一是 LayerRecord 可被多个基字区间引用，共享色槽和重复 RGBA 也各有含义。二是 CPAL 可复用 colorRecords，各 palette 的起始索引、BGRA 字节次序与 0xFFFF 必须分别解释。
- 不确定性、验证、成立条件。RGB 是否最终可见还取决于几何遮挡、字形整形、应用前景和 palette 选择；目标结论仅覆盖静态图层引用。范围只收受支持的 SFNT、COLR v0、明确版本的 CPAL。三字两配色的自建安装字体考查共享、前景、未用槽、重复颜色、越界；与 fontTools TTX 的原始表、FreeType 枚举互证。历史 font-rollcall 比家族名/样式链接，glyph-proof 比较整形轮廓，ufo-dependencies 跟踪源字形组件；均未跨成品字体的 COLR 和 CPAL 复原引用关系。

## P07 ENVI 谱库的传感器波段重采样

- 用户、任务与证据。遥感数据分析师将实验室或现场光谱用作传感器影像的参照，两者的中心波长和带宽往往不同。USGS 谱库同时发布实测光谱与卷积到多个仪器响应的产品，演示这种实际交付。对落在测量范围外或坏带附近的目标波段，推测出的“平滑值”会让结果看似有测量支撑。[USGS 谱库与应用](https://www.usgs.gov/publications/usgs-spectral-library-version-7) [ENVI 谱库格式](https://www.nv5geospatialsoftware.com/docs/spectrallibraries.html)
- 核心动作与可观察改善。读取本地 ENVI Spectral Library 头和配套二进制，明确谱行、波长列、端序与浮点类型，以 nm 统一源、目标中心及 FWHM。给定源 FWHM 范围上的分段常值和目标高斯响应，在两者半高宽相交区间积分并归一化，把输出展开为每一目标带的源波段编号、积分权重、贡献值与有效覆盖。无重叠生成缺测，部分支撑显式标记。可观察指标是相同物理谱用 nm/µm 表示时数值一致、一个越界目标只产生缺测、贡献值之和复算得到结果。
- 三个参照。NV5 ENVI 支持中心波长、带宽或实际滤波响应等不同输入；Spectral Python BandResampler 清楚定义源带内常值、目标高斯、FWHM 交叠积分及 NaN；EnMAP-Box 允许用户提供中心波长和 FWHM 目标参数。[ENVI](https://www.nv5geospatialsoftware.com/docs/SpectralResampling.html) [BandResampler](https://www.spectralpython.net/class_func_ref.html#bandresampler) [EnMAP-Box](https://enmap-box.readthedocs.io/en/latest/usr_section/usr_manual/processing_algorithms/spectral_resampling/spectral_resampling_to_wavelength_and_fwhm.html)
- 两处难点。一是名义覆盖、实际有效覆盖、坏带或无效值与相交后再归一化不同，源带区间可交叠，几何覆盖率须按并集处理。二是 ENVI 波长单位、谱行排列、字节序和无效值处理可产生形似合理的错误谱。
- 不确定性、验证、成立条件。高斯模型只是只有 FWHM 时对传感器响应的近似，边缘部分支撑会影响结果。不声称估计真实响应或确定材料。首版接受显式源/目标 FWHM（可通过同波长轴外部表提供），明确限定支持的数据类型。验证常值保持、一个对称目标两半等权、完全越界、源坏带、字节序和单位互换，另与 BandResampler 同模型无掩码结果对比。历史 metamer-lamp 研究不同照明下三刺激值，phase-watch 研究时刻折相，均未从实测谱库转至目标仪器带宽。

## P08 COMTRADE 录波的分段采样时钟

- 用户、任务与证据。录波档案维护者与电气测量工程师在交换设备导出的离线 CFG/DAT 时要复核触发前后的样点时间。SEL 介绍不同厂商 IED 导出及比较 COMTRADE 的工程流程。python-comtrade 的实际修复记录表明，缺少可用 DAT 时间戳时，切换采样率后用当前频率套整段样本会算错后续时间。[SEL 实务报告](https://selinc.com/api/download/104557/?lang=en) [修复记录与测试病例](https://github.com/dparrini/python-comtrade/pull/53)
- 核心动作与可观察改善。输入 1999 版 CFG 和同名 ASCII DAT，依据采样率／末样号逐段累积样本时间，显式 DAT 时间戳乘 TIMEMULT 后换到相同时间单位，与分段推算和“首样时间−触发时间”基准并列。报告换段前后样号、推算/记录时间、残差、跳号和倒序；没有数据支撑的一列标记原因。观察是否定位给定夹具里第一处错误的采样号和误差。
- 三个参照。OMICRON TransView 可打开厂商无关故障录波、在时间轴检查模拟和二进制量；python-comtrade 有 CFG/DAT 解析器，项目修改记录列出跨段累积与空时间戳回归；Grid Protection Alliance GSF 提供独立的 COMTRADE schema 与逐记录时间读取/推定。[TransView](https://www.omicronenergy.com/en/products/transview/) [python-comtrade](https://github.com/dparrini/python-comtrade/pull/53) [GSF Parser](https://github.com/GridProtectionAlliance/gsf/blob/master/Source/Libraries/GSF.COMTRADE/Parser.cs)
- 两处难点。一是末样号的端点约定和第一样点零时刻，边界移一位会在整份记录累积偏差。二是缺失、全零、首样合法零、显式 jitter 与不同 TIMEMULT 的时间戳含义不同；声明采样率为零时依赖有效时戳，缺证据就保留未知。
- 不确定性、验证、成立条件。厂商时间精度、没有时区的绝对时间、模拟通道时间偏移均会影响不同文件间比较；项目只研究同一文件的采样行时钟。验证两档采样率、非单位时间倍率、空时戳、非零触发前时间、跳号、整数化时间的舍入容差，检查人工分数计算与独立库在一致语义子集上的结果。输入只读，范围不涉及设备操作、实时采集或保护动作判断。历史 splicemark-bwf 在同采样率拼音轨，EDF Record Islands 按 TAL 恢复间断；本题验证速率端点与同时提供的独立 DAT 时钟。

## 备用 C1：LAS 点云交付统计

- 用户与工作流。测绘交付员接收机载或地面 LiDAR 的 LAS 地块时，先检查坐标范围和回波构成。ArcGIS 将按文件产生统计信息列为加载 LAS 数据集后的质量检查步骤，LAStools 能对照头里声明的回波计数及实测范围。[ArcGIS LAS 数据统计](https://resources.arcgis.com/en/help/main/10.2/015w/015w00000049000000.htm) [lasinfo](https://downloads.rapidlasso.de/html/lasinfo_README.html)
- 动作与改善。先限定 LAS 1.2 未压缩、点记录格式 0–3；按 offset 与 record_length 顺序读点，累积真实数量、return number 直方图和坐标原始整型的极值，按 scale/offset 算物理范围，与 Header 公告逐字段核对。让数据交付员定位哪一个回波桶与哪个坐标维度有误，并提供对应记录位置。
- 三个参照。lasinfo 汇总属性并核查或修正统计；PDAL info 区分源元数据与读点后计算的统计；laspy 暴露点格式、缩放、头记录和逐点数组。[lasinfo](https://downloads.rapidlasso.de/html/lasinfo_README.html) [PDAL info](https://pdal.io/en/stable/apps/info.html) [laspy](https://laspy.readthedocs.io/en/latest/api/laspy.header.html)
- 两处难点。按格式区分回波编号和总回波数的位域；通过文件边界、点偏移和声明记录尺寸区分完整记录、尾部残片与不可解释的附加内容。未知尾部目的应单列，避免把所有尾部当成点。范围比较要考虑缩放单位和头内浮点舍入。
- 不确定性、验证、条件与近邻。点文件自身无法证明地理测量准确，支持范围只含有明确点区终点的 LAS 1.2，跳过 LAZ 与打包预览。验证负坐标和非单位缩放、第二回波计数被修改、截断记录和首末极值点；以 lasinfo/PDAL 的正常文件输出与独立逐点手算核对。[ASPRS LAS 1.2](https://www.asprs.org/a/society/committees/standards/asprs_las_format_v12.pdf) 历史 ShapeLedger 对 SHP、SHX、DBF 的多文件位置，本题重算实测三维坐标范围及脉冲回波频数。该项适用于已有合法点区语料时。

## 备用 C2：mzML 目标提取离子色谱

- 用户、任务与证据。分析化学实验室在仪器导出的 LC–MS 扫描里按已知质量窗口核查材料样品测量。OpenMS 提供参考质量和保留时间列表，多款软件提供选择质荷比观察色谱的工作流。输出的信号强度只能作分析线索。[OpenMS EICExtractor](https://openms.de/documentation/TOPP_EICExtractor.html) [MZmine 原始数据查看](https://mzmine.github.io/mzmine_documentation/latest/visualization_modules/raw_data_overview/raw_data_overview.html)
- 动作与可观察改善。针对公开无害的仪器校准混合物或合成数据，给定中心 m/z、质量容差和保留时间范围，在每个 MS1 centroid 扫描累加范围内全部峰强度，输出源扫描 ID、参与峰索引、每扫强度及按相邻时间梯形累加的面积。用户能复核质量边界的一个峰是否进入，检查低响应究竟是无峰、缺扫还是无支持数据。
- 三个参照。OpenMS EICExtractor 按目标 m/z / RT 抽取强度；ProteoWizard msaccess 可在指定质量区间提取 SIC；MZmine 展示 EIC/色谱与单一扫描质谱的关联，支持回看峰证据。[OpenMS](https://openms.de/documentation/TOPP_EICExtractor.html) [ProteoWizard](https://www.proteowizard.org/tools/msaccess.html) [MZmine](https://mzmine.github.io/mzmine_documentation/latest/visualization_modules/raw_data_overview/raw_data_overview.html)
- 两处难点。按受控词汇辨别 MS 级、质心/轮廓，和二进制数组角色、浮点精度、压缩；ppm 相对窗口、分钟/秒、非等距扫描和缺扫会改变数值及面积。零和缺失要分别呈现，跨明确缺口的积分段单列。
- 不确定性、验证、条件与近邻。仅在支持的 centroid MS1、可识别的扫描时间单位、配对 m/z/强度数组、无压缩或 zlib 下交付；不从离子信号推断化合物身份。手工小谱含两个命中和一个边界外峰、插入 MS2、分钟/秒、缺损数组、非等距面积，再用 ProteoWizard 指定相同参数抽取色谱。标准示例可供检查字段编码。[HUPO-PSI 示例](https://github.com/HUPO-PSI/mzML/blob/master/examples/1min.mzML) 历史 Aperture Card 按成像二维面积积光，hankel-decay 估计时间序列极点；本题沿扫描 ID 在一维质荷比窗口聚合信号。两索引未见此前 mzML、质谱或色谱峰同核登记。

## 三个淘汰的原始方向

- **APNG 动画帧**。动画编辑/归档人员需要追溯某帧残影；Pillow 提供合成后的全画布帧，UPNG.js 提供多帧 RGBA，APNG Disassembler 拆解帧与控制信息；W3C 规范定义默认图是否属于动画、局部混合、延迟后处置。两个难点是默认图和首帧处置规则，以及 SOURCE/OVER 与 PREVIOUS 的保存时机。可用半透明局部帧与首图排除样例对比解码器，颜色空间与内核舍入另计。但历史 20261201-d87c50-P05 已以同样输入、六类组合的合成及保存输出交付，淘汰。[PNG 规范](https://www.w3.org/TR/png-3/) [Pillow](https://pillow.readthedocs.io/en/stable/handbook/image-file-formats.html#apng-sequences) [UPNG.js](https://github.com/photopea/UPNG.js) [APNG Disassembler](https://apngdis.sourceforge.net/)
- **3MF 实例包围盒**。打印前置处理人员想定位一处越界实例；3MF 核心以同一资源重复放置四轮的示例说明组件实例及构建根，lib3mf 读建造项，PrusaSlicer 说明跨对象导入，3MF Consortium 提供矩阵及实体引用规则。两个难点是合成非交换变换和用实际顶点得到旋转后的紧包围盒，校核可用同一子件在两处复用、已知单位和手算极值。扩展模型只在已支持时有结论。历史 20261201-33bd978d-P08 已对 3MF 输入计算同一实例极值并给出越界见证，淘汰。[3MF 规范](https://github.com/3MFConsortium/spec_core/blob/master/3MF%20Core%20Specification.md) [lib3mf](https://lib3mf.readthedocs.io/en/master/source/Cpp/lib3mf_BuildItem.html) [PrusaSlicer](https://github.com/prusa3d/PrusaSlicer/blob/master/doc/3mf-import-matrix.md) [Prusa 测量工具](https://help.prusa3d.com/article/measurement-tool_399451)
- **Surefire 重试**。CI 维护人员要区分持续失败与后来成功。Surefire 明示 flakyFailure/flakyError 表示早期失败和最后成功，failure/error 与 rerunFailure/rerunError 表示最终未恢复。Maven Report Plugin 读 XML 制作 HTML，Jenkins Flaky Test Handler 归并和展示重试统计，GitLab Unit Test Reports 呈现 case 并说明重复名约束。两个难点是错误/失败的归属与多报告标识冲突，官方 XML 例子可作验证。非 Surefire 方言及冲突证据应标未知。历史 20261201-68f0cdf3-P08 的登记明确写“载入 JUnit XML 测试报告和重跑记录”“解析同项历史与显式重试扩展”，同一验收对象，淘汰。[Surefire 重试](https://maven.apache.org/components/surefire/maven-surefire-plugin/examples/rerun-failing-tests.html) [Maven Report Plugin](https://maven.apache.org/surefire/maven-surefire-report-plugin/) [Jenkins](https://plugins.jenkins.io/flaky-test-handler/) [GitLab](https://docs.gitlab.com/ci/testing/unit_test_reports/)
