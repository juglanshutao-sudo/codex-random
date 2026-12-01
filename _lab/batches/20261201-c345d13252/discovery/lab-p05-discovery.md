# P05 调研与候选决策

## 入选建议 · CMX 3600 剪辑交接检查器

剪辑助理在 Premiere 的时间线上选择轨道，导出 CMX 3600 文本，交给另一套剪辑系统。片段的素材名写在注释里，素材时码与成片位置各有入点、出点。对方遇到重叠时需要回原单对号，确定要修改的剪辑点。Adobe 的产品手册证实这个工作流。OpenTimelineIO（OTIO）维护者称相邻记录时间码冲突是常见输入错误，并提供尝试猜测位置的选项。真实 issue 还附过因溶解转场两行表达而得到错误帧数的清单。来源可证需求存在，不能据此估计出现频率或商业需求量。[Adobe 导出流程](https://helpx.adobe.com/premiere/desktop/render-and-export/export-files/export-a-project-as-an-edl-file.html) · [OTIO 适配器及限制](https://github.com/OpenTimelineIO/otio-cmx3600-adapter/blob/main/README.md) · [OTIO 用户提交的带行示例 #895](https://github.com/AcademySoftwareFoundation/OpenTimelineIO/issues/895)

- **输入与输出**：一份 UTF-8 CMX 3600 文本、导出时采用的有理数帧率（必填）。读取 TITLE、FCM、视频硬切、黑场 BL 以及剪辑名注释。输出人读检查报告或结构化 JSON，保留原行号、事件号、素材卷、源及成片时码、逐帧整数位置、源与成片时长、有问题的范围和关联行。支持导出镜头表 CSV。可直接用 Python 标准库，无许可证服务器、账号、网络或素材依赖。
- **差异与价值**：普通多格式转换器侧重转成另一种时间线。此项目保留每项证据的原行与时码，显式记录无法解释的编辑事件，对未覆盖的片段不推断连续性，检查失败仍返回其余有效结果。交接人可从报告定位 EDL 的对应行。生产工具也能计算间隙与重叠，此处主张的是可重复运行的命令行交接工作流，并未声称算法原创。
- **技术难点一**：DF 时码跳过标签，十分钟边界例外；帧位必须采用整数，分数帧率不宜用浮点秒累加。明确检查不存在的标签，以及 FCM 与输入帧率组合。以 FFmpeg 宿主实现的 29.97/59.94 十分钟 17982/35964 帧为独立锚点。[FFmpeg 时间码实现](https://ffmpeg.org/doxygen/trunk/libavutil_2timecode_8c_source.html)
- **技术难点二**：事件为半开区间，素材剪辑与成片时码不同；音轨与画面可以同时出现，溶解在重复事件号下可含零长占位行，变速存在 M2 附行。要隔离这些证据，避免将合法的转场、音轨或变速误报成硬切重叠；嵌套覆盖还要保持已覆盖末端。将单视频轨、统一计数模式、单日素材定义为首版范围，其他情形给出明确诊断。[OTIO 对多轨及变速等支持矩阵](https://github.com/OpenTimelineIO/otio-cmx3600-adapter/blob/main/README.md)
- **最大不确定性**：不同导出方的轨道标签、混合计数模式、跨午夜、变速和片名注释有差异。只有错误码、真实示例结构及一组人工造数得到复核时才声称支持相应配置。单列上游 issue 的设备与应用版本不详，未来需取得自由分发许可的 Premiere、Avid 等导出样本再扩大兼容性。
- **验证与门槛**：从命令行读多行 EDL，至少覆盖两个正常相接的硬切、1 帧间隙和重叠、1 帧时长不一致、缺字段、无效 DF 分钟标签、十分钟换位、24/25 NDF、音视频交错、转场/变速占位与嵌套覆盖。用独立计数器逐帧枚举，验证至少十分钟的 DF 映射。[真实转场事件](https://github.com/AcademySoftwareFoundation/OpenTimelineIO/issues/895)以自行编写的等价示例测试。检查原文不变、CSV 可回读、JSON 有原行号，给出可供 CI 区分的退出码。若无法可靠识别转场等覆盖边界，收窄输入并明确报告；若不能复现有效切点与整数范围，则退回调研。

## 未选备选

1. **公交末班接驳复核**。排班员输入 GTFS 静态文件、服务日和指定两趟末班车，输出换乘站、可用时间、最低要求、缺少秒数及参与行。可用跨午夜 24 小时以上的时间和 service exceptions 检验，难点是服务日展开与由站点/线路/具体行程决定的规则优先级，风险是静态表没有实际延误。普通 CPU 可运行，未来需要真实线路和人工核对的接驳结果。[GTFS 规范](https://gtfs.org/documentation/schedule/reference/) · [Google Transit 导入错误](https://developers.google.com/transit/gtfs/guides/static-errors-warnings)
2. **数字报纸 OCR 边框质检**。馆藏质检员输入 ALTO XML 和扫描尺寸/DPI，获得按页越界的文本框、转换后的像素范围及人工确认清单。像素与 inch1200 单位换算、校正图与原扫描坐标系的关系是两个难点；独立已知尺寸页和 300 DPI 物理尺寸可验算，若缺图或 DPI 则标为无法换算。标准库加任意支持图像尺寸的解码器即可，不需重跑 OCR。[美国国会图书馆 ALTO](https://www.loc.gov/standards/alto/about.html) · [ALTO 4.2 模式](https://github.com/altoxml/schema/blob/master/v4/alto-4-2.xsd) · [ABBYY 的原图坐标选项](https://help.abbyy.com/en-us/finereaderserver/14/help/idd_formatsettingsalto/)
3. **数据采集问卷可达性见证**。问卷设计者输入一份 FHIR R4 Questionnaire 的布尔/枚举子集，获得每个题目可出现的一条答题路径或矛盾证据。需要处理多条件 any/all 与父组门控、不可见题目的未作答值；在小型所有答案组合上穷举验证。扩展表达式和重复组须报告局限，工具只处理空白表单配置，无病历数据依赖。[HL7 Questionnaire 定义](https://hl7.org/fhir/R4/questionnaire-definitions.html)
4. **键盘矩阵鬼键复现单**。手工制板者输入无二极管的行列矩阵、常用三键组合和实际布键，输出额外会被扫到的行列及重点台架按键测试单。难点是区分未装键与逻辑换层，以及实际电路导通路径；2 × 2 教学矩阵作独立真值，换方向/加二极管作为对照。风险是固件去鬼键和自定义扫描会屏蔽电气层结果。只需离线配置文件，在支持的规则内生成台架排查顺序。[QMK 矩阵电路示例](https://docs.qmk.fm/how_a_matrix_works) · [QMK 硬件配置](https://docs.qmk.fm/reference_info_json)

建议优先 EDL。公开文档、用户失败样例、独立时码实现能在同一诊断链路交叉验证，且最小版只需文本和明确帧率。备选不同程度依赖现场接驳、扫描、复杂问卷或真实硬件验证才可外推。

### 可合法复现的实际外部输入

已从 OTIO 官方适配器固定提交 [4b02a66 的样本目录](https://github.com/OpenTimelineIO/otio-cmx3600-adapter/tree/4b02a6668b4ddb435bd6b8e7459e1dbd170938df/tests/sample_data) 下载 25fps、Premiere、Avid、gap_test 四个未改动样本及 Apache-2.0 LICENSE 至临时调研目录。25fps 以 FCM 标注 NDF；Premiere 与 Avid 示例均没有 FCM，因此计划兼容显式覆盖模式，或对整数帧率用唯一合法 NDF 计数；分数帧率的歧义要提示。gap_test 的片名注释省略星号。正式立项后可在保留上游许可与版本的条件下直接运行这些外部回归样本。
