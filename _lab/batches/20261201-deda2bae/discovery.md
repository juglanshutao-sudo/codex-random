# 批次 20261201-deda2bae · CLI 候选调研

检索及正文查阅日统一为 2026-12-01 UTC。标明文档版本、议题或帖子日期之处取自正文。滚动文档仅记录查阅日。下文的产品设想与验收例均为调研者提出，不能据此推断市场规模或原作者已验证该产品。

## A · 剪辑版字幕重定时

字幕组成员已经对准几处对白，换片源后广告删除或片段插入导致后半段漂移。输入 SRT、命名分段的配对时标 TSV 和显式删除区间。输出新 SRT、逐条映射 TSV 与剪口待校清单。按段独立检查锚点单调性，以有理数计算线性映射，最后取整到毫秒。显式删除的 cue 单列，跨剪口的文本交由编辑确认，保留行内标记和换行。单锚点只支撑平移。无锚区域和越界外推应显式说明。验收例：同一行位于广告切除前后两个片段，标出行号和两侧时间，不能把一句话压成零时长。已有软件提供点同步及自动分段，候选价值在可复用的人工锚点、可复核的逐行改动记录。

- Subtitle Edit《Point Sync》，操作步骤、同一行重新设点、按原行顺序和非线性漂移。提供使用者从视频为多处台词定点的实际流程。[原文](https://github.com/SubtitleEdit/subtitleedit/blob/main/docs/features/point-sync.md)
- ffsubsync README 的失败补救，列举剪广告、导演剪辑、拼盘的中途失配及 split penalty。支撑时间轴跳变，也显示自动竞争方案已经存在。[原文](https://github.com/smacke/ffsubsync)
- Aegisub《Shift times》，阅读移动范围、开始/结束边界与按时间/帧移动选项。支撑限定字幕行范围的编辑习惯。[原文](https://aegisub.org/docs/latest/shift_times/)

## B · gettext 目录占位符审计

本地化维护者需在交付多语言 PO 前定位编译错误。输入 PO 目录，可选基础 POT。输出按语种、上下文、源引用、译文下标和具体参数定位的 TSV/JSON。先依 PO 元数据解析多行转义、复数和 fuzzy/obsolete 状态，按条目标志选择 Python 百分号或 brace 语法，以字段名、位置、格式和嵌套字段建模。报告缺失、意外字段与不兼容类型，单列无法判定或未翻译的条目。支持有名参数调序和字面量转义，避免武断地给没有格式标志的自然语言百分数报错。按目标语言复数规则考虑单复数源参数的合法差异。验收例：两个复数译文一项重排且保持字段，另一项误写字段名，只有后者列出差异。已有检查器成熟，差异点是批次跨语言归因和修订清单。

- Django 5.2《Translation》，pluralization 小节给出不同占位符名称导致 compilemessages 失败的具体信息，说明译者在构建阶段遇到的症状。[原文](https://docs.djangoproject.com/en/5.2/topics/i18n/translation/#pluralization)
- Weblate《Checks and fixups》，阅读 Python brace format 与 Python format 检查、标志及差错提示。说明两种格式应区分。[原文](https://docs.weblate.org/en/latest/user/checks.html#python-brace-format)
- Translate Toolkit《Descriptions of all pofilter tests》，查看 printf、pythonbraceformat 和 nplurals。作为占位符异常与复数数量检查的独立对照。[原文](https://docs.translatehouse.org/projects/translate-toolkit/en/latest/commands/pofilter_tests.html)

## C · 多语字稿的字体缺字与回退校样

排版者要在交印前找到缺字的位置，并将需替换字体的词段送给设计师。输入 UTF-8 字稿、确定的有序 OTF/TTF 字体和语言/脚本设置。输出行列、上下文、字符序列、回退字体以及失败原因的报告和按字体分组的用字表。先查 cmap，再在有文字上下文的 run 中 shaping，以 cluster 映射回源文本并重试备用字体，不逐个拆分结合符和连字。对变体选择符等需单列未经确认的视觉差别。验收例：主字体缺失某字、备选覆盖时列入回退；两字体均缺时定位原文并标为未覆盖。该流程仅验证指定字稿和字体的字形解析；渲染器的轮廓显示及印刷效果需另行打样。

- Typst issue #5137，2024-10-05 的需求及讨论，用户希望遇到所有字体均缺字时得到告警。仅据此确认用户诉求，不推断当前版本状态。[原文](https://github.com/typst/typst/issues/5137)
- HarfBuzz《Clusters》，阅读 ligature、conjunct、cluster 与 grapheme 的区别、合并/拆分与源码位置映射。[原文](https://harfbuzz.github.io/clusters.html)
- fontTools《subset》，读取 --text-file、--unicodes、缺 Unicode 的默认处理及缺 glyph ID 的另一套默认值。说明仅成功产出子集文件不足以完成覆盖检查。[原文](https://fonttools.readthedocs.io/en/latest/subset/)

## D · GTFS 节假日与跨午夜服务日解释

公交数据编辑要回答某天为何少了一班车、凌晨一班归哪天。输入本地 GTFS ZIP、日期、线路或车次及服务日/民用日视角。输出每项 service_id 的周规则、日期范围、例外行、最终判断及关联车次；民用日视图显示原服务日与原始 stop_time。实现以单 feed 为范围，从 trips/stop_times 建索引、展开 calendar、覆盖 calendar_dates，加班型纯例外 feed 也需支持。按 feed 内最大延后时刻确定民用日期窗口回看几天，使用 agency_timezone，并按规范的当地正午减 12 小时定义服务日起点。对重复冲突例外行报告输入异常，未填时刻和频率型服务单列。验收例：周日常规班取消、新假日班增开；前一服务日 24:40 和当日 00:40 均可出现在同一民用日，两条记录可追到不同服务日。

- GTFS Schedule Reference，查阅 Time 类型、calendar 与 calendar_dates 例外类型 1/2，以及可只靠日期枚举服务的条件。[原文](https://gtfs.org/documentation/schedule/reference/#calendar_datestxt)
- MBTA GTFS 文档，agency 明确其程序生成的 calendar_dates 不易人工阅读，calendar_attributes 增补可读名称，并提醒某些 service_id 专供票价时段。它是运营方明确的需求证据。[原文](https://github.com/mbta/gtfs-documentation/blob/master/reference/gtfs.md)
- MBTA LAMP Public Data 的历史档案方法，以 2022-12-25 为例筛选当日适用的档案记录。该筛选解决 feed 版本适用范围，版本内的班次还需继续读取日历。[原文](https://performancedata.mbta.com/)

## 备选 E · 针织图解行间针数校对

从有图例的文本针法表、起针数与各尺码重复次数，生成逐行消耗/产出账和首个不匹配的行对。自定义针法带输入/输出数量，处理空格符、加减针、重复块和边针；短行折返超出首版语法时给出未知状态。验收例：织两针并一针加一绕线，产出与消耗持平，图上的“无针”方格不计入针数。设计师可把报告随图样交给校对者。

- Stitchmastery《Validating charts》文档的相邻行检查及两行一并标识，属实际校稿流程。[原文](https://stitchmastery.zendesk.com/hc/en-us/articles/360008863077-Validating-charts)
- 针织技术编辑 Kate Atherley《There’s Nothing There!》，阅读无针方格、实际起针数与可见列数不一致的示例。[原文](https://stitchmastery.com/theres-nothing-there-guest-post-from-kate-atherley/)
- Stitchmastery《Explicit and implicit repeats》，阅读显式重复与显示/展开的隐式重复的区别。[原文](https://stitchmastery.zendesk.com/hc/en-us/articles/360008210593-Explicit-and-implicit-repeats)

## 备选 F · 现场演出母带曲界校对

接收单个 CD-DA 规格 WAV、Audacity 导出标签和曲目表，生成 CUE 及逐曲样本/帧误差表。取整到每秒 75 帧，保留原始标签位置；区别实际音频的 INDEX 00 pregap 与 INDEX 01 曲首，检查曲序、帧对齐后的重复点和末尾越界。验收例：两个标签量化到同一扇区时列出两者与原时间；唱片制作人可修正后再送制盘。

- Audacity 官方手册《Burning music files to a CD》，阅读 Gapless burning 中现场演出、精确划段以及整轨 WAV 配 CUE 的制作流程。[原文](https://manual.audacityteam.org/man/burning_music_files_to_a_cd.html)
- Audacity 用户与维护者论坛，2017-05-28 至 31，需求和具体回复包含一条完整 WAV 的曲界标记与 CUE 手写流程。[原文](https://forum.audacityteam.org/t/burn-audio-cd/45798)
- IETF RFC 9639，§8.7 的 CD-DA track 与 index offset、588 样本约束和 FLAC/光盘 TOC 偏移差异。该节是嵌入 FLAC 的 cuesheet 定义，此处只参照 CD-DA 采样/帧比例及 INDEX 语义。[原文](https://www.rfc-editor.org/rfc/rfc9639.html#section-8.7)
