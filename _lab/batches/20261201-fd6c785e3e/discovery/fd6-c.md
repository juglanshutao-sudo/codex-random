# fd6c785e3e 候选研究 C

研究日为 2026-12-01 UTC。以下比较来自实际查看规范正文、产品手册和问题记录，没有运行参照软件。各项均为尚待验证的立项目标。跨团队及历史查重以主批次登记为准。

## P05 · EPUB 阅读顺序核对

**用户与价值**　电子书技术编辑拆章、调整目录或重排稿件后，需要确认读者从目录抵达的章节和小节顺序。calibre 提供文件和目录编辑以及全书检查。W3C 邮件列表有使用者实际遇到跨文件导航顺序错误的报告。我们推断，同时呈现相邻两个目录项、精确目标和阅读序位会缩短隔离原因的操作路径，尚未测量节省的时间。[calibre 编辑手册](https://manual.calibre-ebook.com/en/edit.html) · [出版工作组实际报告](https://lists.w3.org/Archives/Public/public-epub3/2019Jul/0014.html)

**核心与差异**　输入 EPUB 3 压缩包，沿 container → OPF → manifest/spine → XHTML toc → 目标 ID 逐边解析。输出人类可读核对表和 JSON。为每条目录链接标出“脊柱位置、目标 DOM 序位”，在倒序时同时给出前后两个可复查目标，区分文件间和文件内逆序。无目录条目的 spine 文件只作为覆盖信息。和通用打包校验的差异在于编辑可直接重建触发问题的两个阅读位置。

**参照能力**　EPUB 3.3 的 §7.4.2 将文件顺序和文件内部目标次序同时纳入 TOC 排列建议，产品将次序建议报告为警告。EPUBCheck 的 NAV_011 区别 spine/document 顺序并输出源位置，是诊断精度基线。calibre 支持从标题生成并直接编辑目录，可作为人工核验与修复环节，拟交付仅覆盖审核和导出。[W3C EPUB 3.3](https://www.w3.org/TR/epub-33/#sec-nav-toc) · [EPUBCheck 消息表](https://www.w3.org/publishing/epubcheck/docs/messages/) · [calibre 编辑手册](https://manual.calibre-ebook.com/en/edit.html)

**难点与不确定性**　1. 目录文件和包文件的基路径各异，要正确解析片段、相对路径、百分号编码及包内层级。2. 分开处理失效 idref、缺失文件、缺失锚点、同文件不同锚点和无锚点的文档开头。未知主要在 SVG、外部资源、多个 rendition 及其他合法特例的适用范围。报告应给出适用范围及未检查项。

**V0 与验收**　用小型真实结构的 EPUB 3 测量目录解析链是否足够，同时对照一份有合法子目录、无锚点的整章链接以及未列入目录的附录。交付验收注入文件间倒序、文件内倒序、断链及无效 idref，输出可逐项对应；合法副本无错误；包内容不写出至磁盘，损坏输入以结构化错误结束。所需环境为 Python 的 ZIP/XML/URI 工具和可重新生成的原创书稿。适用时另取 EPUBCheck 对比交集。

## P06 · PO 复数分支与替换参数核对

**用户与价值**　翻译维护者在提交 PO 变更时，要同时检查多个数字对应的译文、占位符及上下文。Weblate 为多种格式提供由标记启用的检查，Translate Toolkit 的 pofilter 也分开检查 nplurals、printf 和 Python brace。观察到的是公开的质量工作流。待实测的预测是，提供会触发某个分支的最小数字及具体缺失参数，能让维护者直接复现故障。[Weblate 质量检查](https://docs.weblate.org/en/latest/user/checks.html) · [Translate Toolkit pofilter](https://docs.translatehouse.org/projects/translate-toolkit/en/latest/commands/pofilter_tests.html)

**核心与差异**　读取 PO 条目、上下文、状态和 Plural-Forms。解析受限表达式，在声明的有限域内生成每个目标形式最小的 n。基于格式标志比较翻译与源参数，给出条目行号、索引、样例数字及参数差异。明确区分未翻译、模糊翻译、已废弃条目和格式解析失败。和常规合格/不合格检查的差异是把运行时选择路径连接到参数诊断。

**参照能力**　Python gettext 的 ngettext 使用目录头公式选取复数索引，npgettext 还区分上下文，这是数字见证的参考语义。Weblate 按格式标志启用检查，避免将普通文案中的百分号误判。Translate Toolkit 给出不同格式测试及命名、位置、匿名替换字段的实例。项目目标是预期分支和参数可以审计，支持的格式族需逐项列出。[CPython gettext](https://docs.python.org/3/library/gettext.html#gnutranslations-class) · [Weblate 质量检查](https://docs.weblate.org/en/latest/user/checks.html) · [Translate Toolkit 各项检查](https://docs.translatehouse.org/projects/translate-toolkit/en/latest/commands/pofilter_tests.html)

**难点与不确定性**　1. 有上限地解析嵌套三元、逻辑运算与短路，标明抽样域，不把未采样当作数学不可达。2. 分清转义符、命名参数重排、无名参数的位置、更改类型、带上下文的同文条目及换行串。不同语言中表达单数时可能省略计数，首版应明确处理选择与合法省略，避免武断为每个分支使用同一源模板。未知主要在 C printf 变长精度/位置参数与 Python 格式的交界；超出实现能力时输出未检查。

**V0 与验收**　用双形与三形式目录验证分支示例，构造一个仅在 n=11 返回越界值的公式。交付测试还应覆盖多行字符串、字面百分号、同名异境、废弃条目、缺失形式、合法命名参数重排和损坏格式；有下标及重现值，合法输入保持干净，输入不变。所需环境为 Python、原创翻译目录和一个独立的分支选择参考实现。

## P07 · 用时间锚点重定 WebVTT 字幕

**用户与价值**　视频编辑师从旧版剪辑沿用时间对齐过的字幕。Subtitle Edit 的维护者记录了把另一份字幕的时间码作为两个以上同步点的工作方式。Aegisub 记录了手工对全选、选中行或余下行做平移的过程。推断旧版字幕存在多段伸缩时，可重放的锚点表和逐段变形报告有助于交接和复核。[Subtitle Edit 同步工作流](https://www.nikse.dk/se/) · [Aegisub 时间平移](https://aegisub.org/docs/latest/shift_times/)

**核心与差异**　输入 WebVTT 和严格递增的旧版/新版毫秒对应点，对 cue 起止和内嵌逐词时间一起应用分段仿射映射，输出重定时字幕与段落斜率、使用到的区间、无法表示的结果。保留语音标签、标识、样式、说明等。与全局平移的差异可用三个不共线的锚点直接检验；点同步本身已有成熟参照，特色是针对 WebVTT 的逐词时间一致性、干运行和可重放输入。

**参照能力**　W3C 规定可重叠 cue、非递减开始时刻、严格正时长及内嵌时间戳的严格次序。Subtitle Edit 提供手动输入多个同步点，是拟支持的输入工作流。Aegisub 提供起止/行范围和平移历史，可用作固定偏移基线及报告表述参照。[W3C WebVTT](https://www.w3.org/TR/webvtt1/) · [Subtitle Edit](https://www.nikse.dk/se/) · [Aegisub](https://aegisub.org/docs/latest/shift_times/)

**难点与不确定性**　1. 四舍五入可能把非空 cue 或内嵌时刻压成相同毫秒，须可重现地拒绝，不能默默改动内容。2. 避免改写 NOTE、STYLE、REGION、cue 设置、包含转义符的文本及不属于时间的标记。时间轴遭硬切、删去一段、或 HLS 的本地/全局时间映射时，连续锚点映射的含义有限；未知输入应明确说明。

**V0 与验收**　从三锚点和保留的第四个时间对应点，比较固定偏移/单直线/分段映射的误差，先确认存在可检验的非线性样例。交付重读结果并核对逐字段保真、内嵌时间、跨段 cue 和原有重叠。锚点之外有明确策略，重复锚点、时序倒退和毫秒坍缩提供可操作的错误，保留原输出。需要 Python、WebVTT 标准和含有注释、样式、逐词标记的原创字幕。

## 备选 · 跨时区周期事件核对

**用户与价值**　日程系统维护者导入固定当地时间的周期活动后，可查看指定地区的 UTC 时间变化、缺失的当地时刻及重复时刻。dateutil 的手册演示从月末开始按月生成会跳过部分月份，这是可核实的意外行为；本工具能否缩短排查耗时仍待测。[dateutil recurrence](https://dateutil.readthedocs.io/en/stable/rrule.html)

**机制与参照**　输入明确支持的限定 RRULE、IANA 区域和有界的日期窗，生成本地候选，经 UTC 往返校验结果并记录每次选择或跳过的证据。RFC 5545 的日期时间与重复规则是语义依据，Python zoneinfo 为时区转换和 fold 提供基础，dateutil 的月末实例给出可独立检查的基准。[RFC 5545](https://www.rfc-editor.org/rfc/rfc5545.html) · [Python zoneinfo](https://docs.python.org/3/library/zoneinfo.html) · [dateutil recurrence](https://dateutil.readthedocs.io/en/stable/rrule.html)

**差异、难点与不确定性**　按日历意图枚举并输出候选及拒绝原因；与单次时区换算的行为不同。难点为 a) 区分春季缺失和秋季重复时刻 b) 区分月末无效日期、显式 DTSTART 与 RRULE 生成的实例。规范和后续勘误对 gap 处理有讨论，需要明示选定版本和政策，不能把某个库当前行为当作跨平台真值。技术条件为有版本记录的 tzdata、Python 和原创样例。

**V0 与验收**　手工推导纽约 2024 年春秋各一个过渡以及从 1 月 31 日开始的月度规则。指定窗口内每个候选有时间、偏移与选择依据，月末序列与参考示例一致，输入窗或规则超出支持范围时报告，输出与系统 tzdata 版本一起保存。
