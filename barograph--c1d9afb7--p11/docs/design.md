# 立项与依据

项目 20261201-c1d9afb7-P11，负责人 /root/p11，D 类创作工具。登记提交 40653bc，目录 barograph--c1d9afb7--p11。目标是使排练带领者能输入不同密度的节奏，拿到可裁开、重排、改谱再印的小节卡。

维多利亚州教育部门的课堂材料在 “I Have, Who Has?” 活动中要求教师打印、裁切、向每个学生分发一张卡，然后用念奏或身体打击演奏卡上的节奏。资料支持裁卡和演奏这一场景。原创变体可重排、可按声部编辑，是本项目据此选定的设计目标。我们没有对该活动的师生开展访谈或试教。[课堂活动原文，第 3 页](https://arc.educationapps.vic.gov.au/48dbb9e6-c9e4-4248-a321-8fce87f0aeda/Beat%20and%20Rhythm%20Game%20Instructions.pdf.rsf#page=3)

| 对照 | 可检验的做法 | 本项目如何处理及其范围 |
|---|---|---|
| LilyPond | RhythmicStaff 用于单线节奏谱；比例间距能表达时值，也会占更多横向空间。[说明](https://lilypond.org/doc/v2.24/Documentation/notation/proportional-notation) | 每声部一线，在保证共时对齐后对时值取平方根，让长时值为密集短音让出空间。复杂总谱及任意连音由成熟记谱器处理。 |
| MusicXML 4.0 | scaling 将版面单位换算成毫米，页边距与尺寸共享一套坐标。[规范](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/scaling/) | 从页面到字形直接使用毫米，纸面校准线 30 mm。未实现 MusicXML 交换格式。 |
| VexFlow | Formatter 把声部的 tickable 组织为对齐的 tick context，并检查时值。[实现说明](https://www.vexflow.com/build/docs/formatter.html) | 每小节先合并声部的事件起点。自动断行、卡框和印刷页面由独立布局器生成。记谱范围为无音高节奏。 |

在命令行写谱是本项目选择，产物用墨色单线谱、低对比虚线裁框和小节编号。声部核对、谱源保存、SVG 导出和整册打印使流程闭环。最关键的不确定性是紧纸宽下小节原子性、密度适配和多声部对齐能否同时成立。V0 用八小节强弱密度交替的合成输入比对全枚举。V1 的验收还要求改谱后重新打开源文件、跨纸型重排和导出真实的乐谱页面。

运行条件为 Python 3.10+。图片与 PDF 的发布校样需要可选的 Inkscape 和 Poppler。原始三方资料仅用于设计对照，未复制其中的谱例或实现。
