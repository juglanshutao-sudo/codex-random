# 创作与研究记录 · 2026-12-02

面向做图像诗小刊的中文作者。交付可以另存复排的工程、可选字的印刷版与完整顺读稿。约束是句子越过壶把等空腔时需保持读序，改字数后仍能判断有无漏排，换设备可能改变字形。

|方向|文字、空间与操作|取舍|
|---|---|---|
|照相制版暗房|全屏黑底，反白字，暖色曝光蒙版；按住曝光显露空腔|反相画面与最终白纸印样差异大|
|折页诗集|米白双页，左原文右成品，翻折遮住其中一页|适合通读，但移动顶点时外形和字距控件难以并看|
|器物标本校样台（选定）|浅绿灰工作台，墨绿宋字，朱砂点线，中央纸样、侧边排字栏；编辑模式叠加孔洞与顶点|图形和排入文字同屏，手机先看同一张样纸再改稿|
|活字字盘|黑木色抽屉，方格字粒，底部空间存放溢字，拖动字盘拼形|把连续诗暗示成逐字手排，妨碍读序和孔洞理解|

排版参照固定于 [codex-designer 8485e3b](https://github.com/juglanshutao-sudo/codex-designer/tree/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3)。实际读取 SKILL.md、design-methodology、craft-patterns 与 delivery。中文字形使用可分发的思源系 Noto Serif CJK SC 子集。高对比细线限定在纸边与标注，编辑由显式控件触发，焦点有轮廓。

## 来源、事实与推断

- [Inkscape Beginners’ Guide / Flowing Text into a Frame](https://inkscape-manuals.readthedocs.io/en/latest/flowing-text-into-frame.html)，读取完成图像诗的操作、章末 octopus 图注与文字转路径警告。文档让作者写文本、画路径、选择两者并 Flow into Frame，可持续修改，转换路径后无法再改稿。我们以同一顺序复做自写水壶稿，在孔洞破坏行段后查看溢字，储存工程并导出保留文字的 SVG。由此推断，独立保存原文是创作者需要的校样约束。这是文档给出的工作流与本项目复做，未经用户访谈。
- [CSS Shapes Level 1 § Basic Shapes](https://www.w3.org/TR/css-shapes-1/#basic-shape-functions)，实读 polygon、fill-rule 和浮动示例。其图形与换行边界可以独立指定。这里直接求整行字框可占的横段，让多个孔能在同一行拆分讨论。没有通用 CSS path 或曲线兼容性。
- [Unicode UAX #14 §6](https://www.unicode.org/reports/tr14/#BreakingRules)，实际读取 LB13/LB14 和 grapheme emergency handling。限制右标点前与左标点后断开，同时以扩展字素为最小单元。作品只实现列出的中式标点集合，不承诺完整多语种 UAX #14、词典断行或双向排字。一个小片段实在容不下组合时记录一次避头尾放宽。
- 近邻 line-foundry 优化矩形连续段落，typecase-proof 做字距校样，lacuna-folio 遮盖原文。此处可画外界与多个孔，整字框均须留在器内，重排后保持原文顺序。

## 技术承诺与验收

最大不确定性是凹边与空腔穿过一个字框中间时，基线采样会误判整字可放；其次是标点、换行及字素在跨孔时跳字。V0 用手算坐标核对穿孔、凹角、跨顶点的整带与矩形，另以 18 组复合字素/顺序/字号验证字框九点与原文重建。V1 再核验真实拖点、画孔、写稿、触屏、工程载回及可检索成品。
