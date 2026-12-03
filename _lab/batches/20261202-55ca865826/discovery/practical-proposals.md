# 本地实用数据工具选题

四个首选均可以由用户导入自己的本地文件。下列数值来自对公开样本的读取，验收项是未来开发项目的目标。文内注明了真实数据、格式参考样例和拟构造的异常样例。

## P05　地震台站 miniSEED 3 记录时轴与断档复核

**谁在什么场景用。** 台站技术员收到日档后，要分清真正的缺测、写入顺序错乱、跨日整记录和重复交付，定位应回查哪个文件偏移。EarthScope 的 MUSTANG 以通道和 UTC 日为单位计算缺口，其方法计算日首、日尾缺口，并区分有容差的采样间隔；设备时钟质量取自记录头，缺项应保留为空。这给出了现实工作流和可对照的统计口径。[缺口定义](https://service.earthscope.org/mustang/metrics/docs/1/desc/num_gaps/) · [时钟质量定义](https://service.earthscope.org/mustang/metrics/docs/1/desc/timing_quality/)

**实际操作、机制与交付。** 选入一组本地 MS3 波形，在样本、记录、通道三级切换。流式读固定头、SID、扩展头，校验 CRC-32C，按源和采样率分段。以第一个样本和末样本后的下一采样时刻界定覆盖区间，保留原文件顺序，再在副索引中排序求区间并集。点击断档可以看到两端的偏移、记录长度、时间、采样率和证据；导出逐记录 JSONL、日汇总 CSV 和事件清单。可直接给出头部时间覆盖；若未解码载荷，报告明确这一点。

**两个难点。** ① 频率或周期、纳秒头、浮点采样率以及数据跨越午夜，都会影响一采样点边界；跨采样率断点需另起段并标出容差口径。② 记录的数据修订版本、重复和部分重叠彼此不同；命中相同时间范围时需保留两份来源，区间并集不能重复累计。CRC 损坏、无样本记录和时钟质量缺项应各自有明确状态。[FDSN 记录定义](https://docs.fdsn.org/projects/miniseed3/en/latest/definition.html) · [FDSN 扩展头和二进制参考集](https://docs.fdsn.org/projects/miniseed3/en/latest/appendix.html)

**实样及许可。** 实取德国地学研究中心发布的 GE.WLF..BHZ 十分钟请求，15,360 字节、30 条 512 字节 miniSEED 2 记录，频率 20 Hz。首条起点 2024-04-30 23:59:40.350 UTC，早于请求窗口，可检验边界裁剪。原始 SHA-256 为 3430fdcb0120340a0b0bd08d97f75cea10d8ed60e63d4e24d00bea8cf2e38953。数据集为 CC BY 4.0，可携数据集 DOI、署名和转换说明再分发。该接口实测直接请求 miniSEED 3 返回 400；发布夹具时用 EarthScope mseedconvert 转成 v3，并比对转换前后的源、样本值与起止时刻。本次读取的是原始 v2，未把转换后记录条数作为既成事实。[原始请求](https://geofon.gfz.de/fdsnws/dataselect/1/query?net=GE&sta=WLF&loc=*&cha=BHZ&start=2024-05-01T00:00:00&end=2024-05-01T00:10:00) · [网络 DOI 与数据权利](https://geofon.gfz.de/doi/network/GE) · [mseedconvert](https://github.com/EarthScope/mseedconvert)

**验收与边界。** 用 FDSN 官方二进制/JSON 对检查结构值；用真波形生成移除一条、复制一条、重排三条、修改一字节四份小样。分别验证缺口准确到一个采样点、覆盖率不重复累计、重排不改变覆盖以及 CRC 错误定位到记录偏移。缺少显式观察窗口时按“首末记录之间”统计；部分小时文件不能自动推断为整日台站掉线。其它实现对照为 EarthScope 的读写和追踪库。[libmseed](https://earthscope.github.io/libmseed/)

## P06　USGS 连续水文观测的时区与资格标记复核

**谁在什么场景用。** 水文分析员合并测站 CSV 或比较两次下载时，需要知道某条读数是否经审核、是否受冰况影响、同一个本地时刻对应哪个 UTC 实例，以及更新究竟改动了哪个值。USGS 说明自动传感器通常每 15 分钟一笔，数据可以延迟，暂定读数还会修订；每个水尺有自身基准，跨站的水位数值不可直接当作同一高程。[连续数据字典](https://water.code-pages.usgs.gov/dataretrieval/reference/read_waterdata_continuous.html) · [USGS 水尺基准说明](https://www.usgs.gov/faqs/why-doesnt-usgs-measure-gage-height-bottom-stream)

**实际操作、机制与交付。** 导入官方 GeoJSON 或 CSV 快照，按测站、time_series_id、参数和统计量分组，保留字符串精度、原始单位、审核状态、完整资格标记数组及 last_modified。将时刻投影到 UTC 与显式选定的 IANA 本地时区，生成时序覆盖图；可过滤“已审核且带 ICE”等条件。两份快照以序列和 UTC 时刻对齐，分别显示值改动、标记改动、仅更新时间变化与增删。导出逐行溯源 CSV、缺测区段、差异表。可附测站元数据指明基准；缺乏共同基准时显示各自单位与参考面。[下载服务与导出格式](https://api.waterdata.usgs.gov/download/) · [OGC 连续观测集合](https://api.waterdata.usgs.gov/ogcapi/v0/collections/continuous)

**两个难点。** ① 夏令时回拨的一小时有两组相同墙钟时间；在 UTC 上去重，在显示时带出 UTC 偏移。无偏移的输入需由来源元数据明确拆解歧义。② 审核状态、资格标记、单位和复测时间是不同维度。同一条读数可同时为 Approved、ESTIMATED 和 ICE；一项数据可有多套序列。仅 last_modified 改变的记录不能伪报数值修订，也应保留原始行索引。

**实样及许可。** 已实取 USGS-01646500 的 2024-11-03 04:00–09:00 UTC，00065 水位共 21 条，首尾分别 2.83、2.82 ft。美东 01:00 分别对应 05:00 和 06:00 UTC。另查得 USGS-13306370 在 2024-01-20 12:15 UTC 的 00060 流量 34.9 ft³/s，Approved，资格标记同时含 ESTIMATED 与 ICE。样例可选 USGS 自产记录，保留机构与提取日期，按该机构数据许可区分第三方来源。[回拨窗口实样](https://api.waterdata.usgs.gov/ogcapi/v0/collections/continuous/items?f=json&monitoring_location_id=USGS-01646500&parameter_code=00065&time=2024-11-03T04%3A00%3A00Z%2F2024-11-03T09%3A00%3A00Z&limit=30) · [冰况记录查询](https://api.waterdata.usgs.gov/ogcapi/v0/collections/continuous/items?f=json&monitoring_location_id=USGS-13306370&parameter_code=00060&time=2024-01-20T12%3A15%3A00Z&limit=10) · [USGS 数据许可](https://www.usgs.gov/data-management/data-licensing)

**验收与边界。** 回拨日 21 条读数全部保留，UTC 时间唯一，八条位于当地重复的 01:00–01:45；冰况样本的两项标记均能独立命中且保留审核状态。用第二份标明为测试变体的快照分别造数值改动、仅元数据刷新、删行，以独立清单逐项比对。按用户指定或元数据给出的间隔计算缺口；不规则采样或同站换单位时返回边界证据。避开水文预测和无参考面换算。

## P07　海底测深 BAG 原生网格与不确定度审计

**谁在什么场景用。** 海洋测绘数据交接时，分析员拿到一组 BAG，要确认哪些水深节点缺不确定度、异常落在哪一层、某区实际分辨率是多少。NOAA 把 BAG 作为公开发布测深网格的格式，普通 XYZ 导出会遗漏不确定度；仅凭一幅深度图看不到这些质量问题。[NOAA 产品说明](https://www.ncei.noaa.gov/products/nos-hydrographic-survey) · [实测调查目录](https://www.ngdc.noaa.gov/nos/D00001-D02000/D00158.html)

**实际操作、机制与交付。** 导入本地 BAG，先读取 HDF5 的高程、不确定度、XML 参考系与填充值，再枚举变分辨率 supergrid。可在原生分辨率下挑选父网格或细网格，查看有效深度覆盖、配对有效的不确定度、异常节点和元数据。导出逐层 CSV、带源文件与网格行列的异常表；空间定位有明确坐标参考时另导出重投影后的 GeoJSON。原数据独立于显示所用的重采样图。

**两个难点。** ① VR BAG 由低分辨率父层与局部细层组成，统计全部父子节点会把区域重复计入；应明确提供逐层统计及按有效覆盖面积计算的汇总，面积口径要写入结果。② 分块读取时要分别判断高程、不确定度的 NoData、零值和有限性，分清缺深度、缺不确定度与超过用户阈值，保留以点为中心的原生位置、垂直单位、参考面和不确定度定义。[GDAL BAG 驱动与 supergrid 选项](https://gdal.org/en/stable/drivers/raster/bag.html) · [OGC BAG 标准](https://www.ogc.org/standards/bag/)

**实样及许可。** 已下载并用 GDAL BAG 驱动打开 NOAA D00158 同次调查的两块 MLLW 数据。固定网格 1,214,889 字节，591×995，元数据显示高程约 −135.671 至 −89.489，不确定度约 0.935 至 9.193。VR 文件 448,176 字节，父层 16×16，GDAL 列出 39 个细网格；父层不确定度约 6.330 至 25.258。这些范围只适用于各自层。两者的填充值均为 1,000,000，调查页明确美国公共领域及全球 CC0。适合直接随项目附上。[固定网格](https://data.ngdc.noaa.gov/platforms/ocean/nos/coast/D00001-D02000/D00158/BAG/D00158_MB_4m_MLLW_1of11.bag) · [VR 网格](https://data.ngdc.noaa.gov/platforms/ocean/nos/coast/D00001-D02000/D00158/BAG/D00158_MB_VR_MLLW_7of11.bag) · [调查与许可](https://www.ngdc.noaa.gov/nos/D00001-D02000/D00158.html)

**验收与边界。** 与 gdalinfo 的父层尺寸、原生细网格清单及坐标逐项比对，再抽查各一个父单元/细节点。同一输入以不同分块大小扫描应得相同有效计数。在注明为派生的文件里只给一个有效高程节点置缺不确定度，要求导出的行列、位置与件数都等于植入清单。保存调查元数据里的用途限制，报告仅描述数据交付质量，阈值由用户给出；真实两块文件是同次调查的不同瓦片，不能拿来作同海域改变量。

## P08　PDF/X-4 印前收件检查与逐页专色分版

**谁在什么场景用。** 印厂收件员需要在送 RIP 前回答裁切/出血框是否齐全、输出意图和嵌入字体在哪一页失效、同名专色是否被拆版。Ghent Workgroup 公开的输出测试套件把真实工作流问题分解成单个可视觉比对的补丁；PDF Association 解释 PDF/X 对输出条件、字体及印刷色空间的要求。[Ghent 输出测试套件](https://gwg.org/resources/ghent-pdf-output-suite/) · [PDF/X 技术要求](https://pdfa.org/technical-side-and-requirements-of-pdfx)

**实际操作、机制与交付。** 打开本地 PDF 与工作单（预期页数、成品尺寸、出血、允许专色名单），逐页核验 PDF/X 声明、输出意图、字体嵌入、显式/继承/默认页面框与实际使用的墨色。先浏览文档对象取得页号、对象号和规则证据，再用 Ghostscript tiffsep 渲染用户所选页的 CMYK/专色版。交付“规则已验、失败、证据不足”逐条清单、分版预览、预期与实际墨色差异 CSV。将支持的规则写在报告中，不把有限规则的通过表述为 ISO 全项认证。[qpdf 的结构检查边界](https://qpdf.readthedocs.io/en/stable/cli.html#option-check) · [Ghostscript TIFF 分色输出](https://ghostscript.readthedocs.io/en/latest/Devices.html#tiff-file-formats)

**两个难点。** ① 页树继承、页面旋转、UserUnit 与嵌套 Form XObject 会改变页面框或资源的实际作用域；区分显式框和由 PDF 默认规则得到的框，追踪具体对象引用。② Separation/DeviceN、套印、专色大小写与替代色空间既影响分版也影响预览。分别报告对象中声明的墨色和指定渲染条件下实际产生的分版；普通 RGB 缩略图不足以验证叠印，加密或渲染不支持时给出相应状态。

**实样及许可。** 已读取 OpenPrinting 的 A4 彩色矢量印刷测试页，42,041 字节、1 页、PDF 1.5，媒体框 596×842 pt，无 PDF/X 声明，适合做真实投件的对照。OpenPrinting 以 Apache 2.0 发布并提供 NOTICE，素材另有附注。正例可并附自行生成、拥有权利的 PDF/X-4 控制页（两块已知墨色和毫米尺寸），通过独立工具确认文件和分版。另实查 GWG 公开套件内的 ALL_X4 为 6 页 PDF/X-4；包内 ReadMes 规定限工作流测试且商业环境需事先书面许可，因此将该套件列为独立外部对照，发行包只含已获权利的材料。[OpenPrinting 测试页](https://raw.githubusercontent.com/OpenPrinting/sample-files/main/pdf/a4-portrait-vector-color.pdf) · [OpenPrinting 法律与素材信息](https://github.com/OpenPrinting/sample-files) · [GWG 原包及使用说明](https://gwg.org/resources/ghent-pdf-output-suite/)

**验收与边界。** 用 Poppler 复核公开样本的单页尺寸和版本。自制正交样例分别考核缺出血、未嵌入字体、嵌套资源中的专色、同名大小写、双色叠印。单墨块在目标版应着墨、其余无色；混色及套印区域分别按分版像素验收，记录渲染器版本、DPI 和输出配置。RIP 与真实印机的差异保留为输出条件，测试结果不能推断实体机色彩一致性。

## 备选 A　WARC 多卷网页归档的资源与回放依赖复核

数字保存人员将本地 WARC/WARC.GZ 卷和可选抓取日志导入工具，按页面追踪缺 CSS、字体、图片和跨卷 revisit 引用。先流式读取记录，建立 URL、抓取日期、record ID、摘要与位置索引，再分别显示内容校验结果、静态依赖和日志明确记录的资源。可导出缺卷清单、影响页面表、可复现的本地回放定位。Browsertrix 的实际 QA 分开比较抓取与回放的截图、文本、资源请求，说明只验证文件摘要仍不足以回答馆员的回放问题。[Browsertrix QA](https://crawler.docs.browsertrix.com/user-guide/qa/) · [IIPC WARC 1.1](https://iipc.github.io/warc-specifications/specifications/warc-format/warc-1.1/) · [warcio 流式读取与校验](https://warcio.readthedocs.io/en/latest/)

难点一是跨卷 revisit、合法重定向和同 URL 多时间版本的确定性匹配；难点二是区别 block digest、payload digest、HTTP 传输编码及已声明截断。用项目自有 HTML/CSS 并引用本研究已实取的 USGS 观测快照制成可分发 WARC，小样保留内容来源和采集日志；真实馆藏可由用户导入。分别注入缺底稿、变更载荷、删除 CSS 三个故障，核验受影响页面和记录 ID，再和 warcio 校验结果及独立回放核对。第三方网页版权需逐项确认；只从静态链接推测的资源标注“可能依赖”，对运行时实际加载依赖采用已有抓取日志。[warcio 现有外部对照夹具](https://github.com/webrecorder/warcio/tree/master/test/data) · [内容来源的许可](https://www.usgs.gov/data-management/data-licensing)

## 备选 B　多语种 MARC 21 书目原文与转写字段配对审计

面向合并馆藏的编目员。导入 ISO 2709/MARCXML 和可选上一版目录，以记录控制号、常规字段、880 的 $6 关联标识建立配对，列出原文/转写并排视图、孤立引用、重复序号、合法独立 00、损坏原始偏移和复核 CSV。难点一是 ISO 2709 字节长度与 MARC-8/UTF-8、多音符组合及双向显示；难点二是同一记录中可重复字段的双向标识与保留 00 的例外。国会图书馆持续分发数百种语言和原文字段的目录，其 880 规则明确允许 00，所以简单按数字关联将误报。[美国国会图书馆分发服务](https://www.loc.gov/cds/products/marcDist.php) · [880 规则与实例](https://www.loc.gov/marc/bibliographic/bd880.html) · [字符集和字节语义](https://www.loc.gov/marc/specifications/specchargeneral.html) · [pymarc 读取与故障保留](https://pymarc.readthedocs.io/en/latest/_modules/pymarc/reader.html)

真实数据可从德国国家图书馆的公开 MARC21 元数据获取，DNB 提供书目元数据的 CC0 许可；仅提取所需的目录记录及标识，书籍全文不随包分发。另有美国 MDSConnect 的多语种原始记录可供独立测试。验收覆盖正常中/拉脚本对、反向标识错误、合法 00、重复序号和可单独追踪的坏字节记录。一条坏记录应保留原字节位置且不阻断其后可读记录。候选阶段已读规则与下载说明，尚未从大批次中选出含 880 的具体记录；晋级后再固定编号及哈希。[DNB 开放授权说明](https://www.dnb.de/SharedDocs/Downloads/EN/Professionell/Metadatendienste/Rundschreiben/rundschreiben20150701TiteldatenKostenfreiEn.pdf) · [DNB 数据目录](https://data.dnb.de/DNB/) · [美国 Books All 下载索引](https://catalog.data.gov/dataset/books-all)
