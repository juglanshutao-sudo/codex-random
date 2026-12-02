# 四个有需求证据的项目及两个备选

查阅日为 **2026-12-01 UTC**。以下是选题阶段的外部证据、产品边界和拟验收用例。日期注明原始文献或问题报告的日期，滚动文档采用查阅日。需求证据能说明有人实际执行工作，但无法证明有多少人会采用本项目。下文的测试均为拟执行，只有环境探查已经运行。

## 1 · 声场交班单 / Take Roll（实用）

**使用者与交付。** 现场录音师或后期助理把拍摄日目录交给命令行，得到按素材文件列出的场、条、声道表和逐文件异常清单。单元格保留数据出处，声道表分列“文件内顺序”和“录音机输入号”。项目名建议 `take-roll`。

**需求与优秀参照。**

- 2024-09-20 一位 FFmpeg 用户公布了自己的探测输出，提到评论字段中出现的信息不足以读出 Adobe 或 Avid 显示的轨道数据。这是一条具体的读取需求，也说明不能将文件级注释直接作轨道名。 [FFmpeg 邮件原文](https://ffmpeg.org/pipermail/ffmpeg-user/2024-September/058703.html)
- Sound Devices 的 Wave Agent 用户手册展示了每日声报和 CSV 导出，给出场、条、圈选、时长、备注和轨道信息，说明哪些字段会随素材交接。拟借鉴场记字段选择及缺省显示。 [Wave Agent 手册，第 23 页](https://cdn.sounddevices.com/wp-content/uploads/2019/04/waveagent_en.pdf#page=23)
- AETA 4MinX 实现说明（2013-12-16）逐项列出录音机实际写入的 iXML 标签，其中包含 `CHANNEL_INDEX`、`INTERLEAVE_INDEX` 和 `NAME`。测试应专设两套编号不相等的样本，避免重新混淆。 [AETA 实现表](https://www.aeta-audio.com/downloads/legacy/4minx/AETA_4MinX_iXML_Implementation.pdf)
- BWF MetaEdit 的技术视图分列 PCM 参数、样本率和元数据块是否存在，为“已读出、仅存在、缺失、无效”分级提供了参照。 [MediaArea 技术视图](https://mediaarea.net/BWFMetaEdit/tech_view_help)

**核心决策、难点与验收。** 支持明确列出的 RIFF/WAVE PCM 布局，流式跳过音频数据，遵守块长度和奇数字节对齐。一个多声道文件一条素材记录；两台机器录到同一场次、同一条号应各自保留。以样本数和采样率表达时长，遇到未知格式要标出；若要显示 SMPTE 帧码需额外解析帧率与 drop-frame 语义。最小可用成果为可排序 CSV 两表与逐文件诊断。验收包括 48 kHz 精确时长、前置奇长 JUNK、不同文件内顺序的输入 4/6、缺 iXML、截断块、同名不同路径、转义后的逗号及引号。可用 Python `struct`、标准 XML 和 `csv`，用本机 `ffprobe` 独立复核可见的通道数和时长。

## 2 · 字样接力 / Glyph Relay（出版工具）

**使用者与交付。** 发行前把本地字体子集和真正要印或发布的 UTF-8 文稿交给工具；按指定字体顺序找出每个码位首次有映射的位置，列出触发后备字体或找不到任何映射的文稿行、列、上下文和频次。项目名建议 `glyph-relay`。

**需求与优秀参照。**

- 2022-10-10 有人用越南语和约鲁巴语例文复现后备字体接管某些附标的现象。2024-09-20 另一份用户报告定位到 Noto Serif 的下标数字。这两案支持逐字返回出处，亦提醒须检查真正交付的字体文件。 [Google Fonts #5385](https://github.com/google/fonts/issues/5385) · [Google Fonts #8189](https://github.com/google/fonts/issues/8189)
- fontTools 子集工具提供按 Unicode 或文本文件选字，默认可忽略不在字体里的 Unicode。该行为解释了为何本工具需要将缺字作为清单中可定位的一部分。 [fontTools subset](https://fonttools.readthedocs.io/en/stable/subset/)
- Google Fonts glyphsets 描述网页分发子集和手工下载字体的覆盖差别，以及字体入库时的语言检查。以随包字体作为输入，将指定顺序写进报告，以便复核。 [glyphsets 工作流](https://github.com/googlefonts/glyphsets)
- Shaperglot 以字串做形态、组合和附标定位试验。以它为能力边界参照，码位报告须把复杂成形、变体选择符等列为待渲染检查，不能将 `cmap` 存在等同于正确排版。 [Shaperglot 设计说明](https://github.com/googlefonts/shaperglot)

**核心决策、难点与验收。** 原文位置按未正规化文本的 1 基 Unicode 码位列号记录；分列控制符、可见码位、需要形态检查的序列。若字体只把码位映到 `.notdef`，按缺失处理。指定一个有序本地字体栈；同一品牌多个子集也当作独立文件。用两个自造小字体覆盖相交字符集，验证先后顺序翻转、完全缺字、重复字多处、非 BMP 字符、分解音标、ZWJ 及 CRLF。CI 退出状态与表内缺字数相符。已实际加载本机 DejaVu Sans，`getBestCmap()` 返回 5,918 个映射；本机有 fontTools 4.61.1，未见 uharfbuzz，本地验收可由 fontTools 生成带已知映射的原创测试字体。

## 3 · 断迹簿 / Trace Breaks（测绘数据）

**使用者与交付。** 实地采集者把 GPX 1.1 导入，看到哪些相邻点因接收中断、休息或转场形成可疑连线；复核候选点后导出新的 GPX，保留原位置及原轨迹顺序，并有跨界距离、时差和切断理由可查。项目名建议 `trace-breaks`。

**需求与优秀参照。**

- OpenStreetMap 的贡献者指南实际列出了分段、区分飞行与巴士行程、清理信号不佳的记录等上传前工作，并要求不要伪造点的位置。这直接约束了输出编辑范围。 [OSM 轨迹编辑指南](https://wiki.openstreetmap.org/wiki/Edit_GPS_tracks)
- Topografix GPX 1.1 以 `trkseg` 表示连续采集的一段，明确以接收丢失、关机为例；规范还分别定义路线点、航点和扩展。使用规范的分段元素，并保留其他类型的数据。 [GPX 1.1 模式，trksegType](https://www.topografix.com/gpx/1/1/#type_trksegType)
- GPSBabel 文档给出按时差或距离切段的使用例，以及两个阈值同时满足的行为。借鉴可调阈值，需逐个记录究竟哪项命中。 [GPSBabel track filter](https://www.gpsbabel.org/htmldoc-development/filter_track.html)

**核心决策、难点与验收。** 多轨、多段按原边界计算，阈值设置显式记录。缺时戳仍可评估距离；遇时间倒退记录专门原因。经纬度用大圆距离处理跨 180°，避免把短行程误判成跨世界跳跃。新段的段级扩展如不能安全重分配，应告警并要求保留原段，而点级扩展连同原点保留。用自造样本覆盖 179.999° 至 −179.999°、零时差、多时区等价时刻、含扩展的心率点、已有两段、航点与路线、阈值刚好相等。分别核对拆分前后点序列、航点、路线和扩展；重复操作应同样分段。Python 标准 XML 或已装 lxml 6.1.1 即可，测试可在完全离线环境完成。

## 4 · 经纬提综单 / Loom Lift（工艺生产）

**使用者与交付。** 手织者把 WIF 织谱转换为可打印的逐梭提综单，在上机前发现最长浮线以及重复单元接缝的浮长，能回到相应梭、经端和系结记录。项目名建议 `loom-lift`。

**需求与优秀参照。**

- Handwoven 出版方的教程引导读者下载项目 WIF、打开织谱，再打印用于穿综和织作；其 FAQ 也说明试用软件有时限制打印。这直接给出了线下织作环节和交付格式。 [Long Thread Media WIF FAQ](https://longthreadmedia.nyc3.cdn.digitaloceanspaces.com/handwoven/WIF_FAQs.pdf)
- WeavePoint V6 手册（2004）介绍 WIF 1.1 互通和两种提综描述可共存；不同模式下所读表示会不同。读取二者后比较，冲突时让使用者看到首处不同的梭与轴。 [WeavePoint 手册，第 20 页](https://www.avlusa.com/downloads/WeavePoint%20V6%20Manual%20%282004%29.pdf#page=20)
- weaveDraft 作者提供了将穿综与提综矩阵重建为组织图的实例，演示 2/2 斜纹、平纹以及双表示一致性检查。借其作为算法结果的外部参照；本工具的核心交付为可拿到织机旁逐梭勾选的纸面指令。 [weaveDraft 示例](https://cloud.r-project.org/web/packages/weaveDraft/vignettes/weaveDraft.html)

**核心决策、难点与验收。** 有界支持 WIF 1.1 常见单轴穿综、显式整数集合、上开口与下开口；声明缺省和空项的解释，提供行列定位。直接提综与踏杆＋系结的两份组织对照，不一致时不静默生成织单。浮线标明布面、经纬方向、有限图样边缘或重复模式，整列不交织须标为跨重复无界。自造绘图作为验算：平纹最长浮线 1、2/2 斜纹为 2、变换开口互补但结果相同、两种编码一格不同定位正确、最后与第一梭连成唯一超限段。用标准库文本读取、CSV、SVG 或 ReportLab 产出打印页，抽查 1/20/21 梭分页边界。当前可用 ReportLab 和 `pdftoppm` 复核页数和打印栅格；真实织机试织仍需另行记录。

## 备选 A · 曝光括号清单 / Bracket Manifest（摄影）

**任务与需求。** 摄影师在 HDR 全景合并前给出一组 JPEG/TIFF 的曝光计量或 EXIF 清单，验证每组是否按约定模式拍齐；当相机交错或证据不足时保留未分配帧和异议证据，导出分组清单。Adobe Lightroom 明确要求 HDR 全景组的张数相同、偏移集合一致并连续拍摄，是可检验的生产约束。 [Lightroom 合并要求](https://helpx.adobe.com/lightroom-classic/desktop/process-and-develop-photos/panorama.html)

**其余参照。** Lightroom Classic 的时差自动成组（2026-06-18 更新）提供可对照的时间基线；Hugin 的 Photos 标签说明手动建栈、一个手持组也可能需要分别对齐，说明只是归为一组不能代表几何对齐；Pillow 的 EXIF API 提供嵌套 IFD 的实现入口。 [Lightroom 自动堆栈](https://helpx.adobe.com/lightroom-classic/desktop/organize-photos-in-lightroom-classic/grouping-photos-stacks.html) · [Hugin Photos](https://wiki.panotools.org/Hugin_Photos_tab) · [Pillow EXIF](https://pillow.readthedocs.io/en/stable/reference/ExifTags.html)

**拟验收与约束。** 对有精确排序和完整曝光证据的批次验证长度、相对偏移与间隔；对机内时间相同、无亚秒、无序号且两种排序都可成立者显式返回不确定。优先读偏移标签，若改用快门、光圈和感光度推相对曝光，则逐帧标清运算前提。全套 3 张/缺 1 张/重复 1 张/两个相机交错/跨分钟的组合应能分别定位。Pillow 13.0.0 的 Exif IFD 和 ExposureTime 枚举已实测可用；限定输入格式可避免引入商用 RAW 解码器。不能从元数据证明各张拍的同一场景。

## 备选 B · 译文参数校阅 / Catalog Witness（本地化）

**任务与需求。** 发行工程师核对本地 GNU PO 中标记 `python-brace-format` 的翻译；产生按消息上下文、复数形式、原代码位置定位的缺失参数、意外参数、格式指令变化和语法错误清单。Weblate 的维护文档介绍了该工作流，指出遗漏格式项可造成错误，并说明项目依赖正确的语言标志。 [Weblate 翻译检查](https://docs.weblate.org/en/weblate-5.13/user/checks.html)

**参照。** GNU gettext 文档给出用途标志、源位置、上下文和复数结构；Translate Toolkit `pofilter` 将 Python 大括号检查和复数槽数检查分开；Babel 的 `read_po` 示范了读取原文件记录位置、标志和模糊记录的 API，适合作交叉检验。 [GNU gettext 手册](https://www.gnu.org/software/gettext/manual/gettext.pdf) · [pofilter 检查定义](https://docs.translatehouse.org/projects/translate-toolkit/en/latest/commands/pofilter_tests.html) · [Babel PO API](https://babel.pocoo.org/en/latest/api/messages/pofile.html)

**拟验收与约束。** 允许交换命名字段顺序；区分引号、双花括号的字面量、嵌套宽度字段、自动和显式位置参数。识别 fuzzy、obsolete 与无标志记录并解释状态。提供有上下文的同文异义消息、两行引号、三种复数、嵌套字段横跨单元格和允许重新排序的黄金校样，按准确位置比对。标准 `string.Formatter` 的嵌套字段位置已通过 API 探查；本机默认 Python 未安装 Babel 或 polib，也没有 msgfmt 可执行文件。若选择此项，可要求声明 Babel 为发布依赖，或缩小并明示支持的 PO 语法子集，先验证离线可安装的途径。

## 历史与本地核对

已对 `/workspace/lab/README.md` 的作品索引及登记快照中的近似机制核对。放弃 BagIt 收件验算、书帖拼版，因为 `20261201-c345d13252` 的 P08、P06 已登记相同机制。GTFS 服务日选题也已搁置，该批 P07 在相近输入上做换乘余量。声场项目的输入是 RIFF 录音、结果是场记及轨道映射，有别于 c345d13252-P05 的剪辑表或 b50fa832-P03 的光盘扇区归属；字样项目与铅字库存游戏的使用行为不同；经纬提综单的轴/踏杆组合与仓库里的钉线画施工谱不共用求解机制。本报告未建立项目目录、执行项目实现、提交或变更登记。
