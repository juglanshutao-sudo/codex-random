# P06 · EPUB 导航寻迹（epub-navtrace）

面向用 Pandoc 或其他排版流水线交付电子书的编辑。输入一个 EPUB 3 压缩包，从 container.xml 定位指定的 OPF，再把每条目录链接的原 href、解析后的包内路径、manifest 项、spine 位置、片段位置和失败环节放进一份可复查的文本或 JSON 报告。可用合成书模拟拆章后的目录错误，再修正并复查。Python 标准库离线运行。现有项目 Foldroom、Forkbook 的产出是纸书排版和互动叙事，本题的产出是 EPUB 文件诊断报告。

## 需求依据

- Pandoc 用户提供了多文件工作流备份，展示转换后目录链接遗失章节文件名，手工补回后可用。维护者在讨论中缩小了触发范围。该历史案例支持“交付前定位转换产物中的路径断裂”这一任务。[Pandoc #9009](https://github.com/jgm/pandoc/issues/9009)
- DAISY 维护者提交过一例测试书导航锚点缺失，并记下 EPUBCheck 的实际文件、行列和错误码。首版应区分包内文件存在与文件内片段缺失，输出编辑者可回到原稿的位置。[DAISY #121](https://github.com/daisy/epub-accessibility-tests/issues/121)

## 规范与三个参照

- EPUB 3.3 §5.6.2、§5.7、§7.2 要求唯一 nav 项、唯一 toc、有效 spine idref 以及导航目标出现在 spine 中；§7.4.2 建议目录跟随 spine 和目标文档内部顺序。因此倒序为 warning；目录未覆盖所有 spine 项不构成错误，导航文档本身可在 spine 外。[EPUB 3.3](https://www.w3.org/TR/epub-33/)
- EPUBCheck 的 RSC-007、RSC-008、RSC-011、RSC-012 能区分资源缺失、未声明、未进入 spine 与片段缺失。借鉴错误分类，另输出成功链接的可读路径及失败链接对应的目录标题与序号；范围收在导航诊断，出版合规交给 EPUBCheck。[消息表](https://www.w3.org/publishing/epubcheck/docs/messages/)
- calibre 编辑器的 Links 报告有来源和目标列，可跳到编辑处。借鉴能从两个方向定位同一问题的记录结构，用离线 CLI 处理流水线产物。[calibre 编辑手册](https://manual.calibre-ebook.com/edit.html)
- EbookLib 的阅读/写作教程把书的 toc、spine、manifest 当独立结构，作者需要正确串起三者。借鉴分层抽象，同时保留畸形引用的原始文本，可供 QA 复查。[EbookLib 教程](https://docs.sourcefabric.org/projects/ebooklib/en/latest/tutorial.html)

## 验收与主要风险

1. 用含嵌套目录、同章两个锚点、相对路径和百分号编码的原创样书，逐项核对目录标题、包内路径、片段、spine 位置及返回码 0。
2. 依次引入缺文件、未声明文件、不在 spine、错误 idref、缺锚点和重复锚点。每种修改须给出与预期一致的诊断和可定位的来源，且一次运行保留其他可验证的链接。损坏输入用单独退出码，不回溯到终端。
3. 交换两个章节或同章两个锚点的目录顺序，收到建议级提示。未收录进目录的合法正文与位于 spine 外的 nav 均不误报。报告结果可通过管道保存和重读。
4. 对同一本书复查两次，生成内容一致。修复问题后相应错误消失；命令不修改输入。限定首版支持默认表现形式、EPUB 3、本地 XHTML/SVG 的普通 ID 片段；对 EPUB 2 与未实现的片段语法给出明确范围提示。处理重复 ZIP 成员、无效 XML 和不明确的目标时，停止该条链路的确定性推断。
5. 演示包含一份有效样书、一份有针对性损坏的样书及输出。测试按完整 CLI 验证正常、错误与不可分析输入三种返回状态。

独立备选为“邮票库存配资费”：用户输入已有邮票面额、每种余量与数封信的目标邮资，通过有界整数分配为所有信件配票，优化总超额并以用票张数打破平局。以枚举小库存检验最优值、核对每封覆盖目标、任何票不重复使用、总额不足时报告差额。实际邮资取用户输入。[USPS 寄信指南](https://www.usps.com/ship/letters.htm)
