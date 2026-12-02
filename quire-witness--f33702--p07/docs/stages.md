# 阶段记录

## V0 · 保住叶位和材料身份

以来源明确的四位小帖和七位教学模型开工。先写手算断言，执行 `python3 -B -m unittest discover -s tests -v`，首次为缺少 witness 模块的红灯。实现叶位、材料节点、无向关系与可见对开，同命令通过 3 项。真实小帖第 2 位缺失，第 3 位仍为 f.72；教学帖位 5 的新叶和旧纸残根可以有不同配对。此时缺少可交付报告。

## V1 · 可携带的检视包

新增命令行查询、CSV 对开与展纸表、来源索引及 A4 结构图。3 个新的导出和反查测试首先因缺少 CLI 而失败，完成后全套 6 项通过。执行 `python3 -B quire.py export examples/cabinet.json evidence/cabinet`；结果见目录。XML 重读获得 8 个材料节点、3 条边，双叶的展纸与实际翻阅次序分开输出。对公开记录执行 `python3 -B quire.py locate examples/jesus-qd2.json --folio 72`，返回第 11 帖第 3 位，无确证边。尚待独立审查与长帖打印核验。


## V3 · 查找只有馆目编号的缺叶，重开交付包

V1 留下的缺叶只能按位置查找。Cambridge UL MS Nn.2.41 将 503、509 留给已失叶；为这一实际编目习惯增加 absent_folio 字段、独立查询、纸面 †、可重新打开的 input.json。新增回归起初因未知选项/字段失败；实现后测试覆盖替换旧纸、重号、长帖分栏与冲突假说。执行 `python3 -B quire.py locate evidence/nn241/input.json --absent-folio 509` → 第 53 帖第 7 位，folio=null，证据 structure 和 numbering。完整套件 12 项通过，其中重开两份保存的完整包逐字节重建。两张实测 PDF 均为 A4 纵向且无裁边，详见[复核卡](verification.md)。本机验证止于打印文件，尚未进行实物装订核查。

## V2 · 宽字母的实际印张边界

/root/p14 在实际 Inkscape 输出上发现，连续宽字母的题名跨出 A4 边界，叶码跨入材料列。主智能体以同类数据复现了回归失败；现在用毫米为每列预留宽度，按字形宽窄缩短纸面标签，局部 SVG 视口限定墨迹范围；完整文本仍在 input.json、材料表和各行的悬浮说明中。已重新导出两份样张，并复跑宽字母档案的 PNG 渲染。核对修正与原案例见独立评审报告。
