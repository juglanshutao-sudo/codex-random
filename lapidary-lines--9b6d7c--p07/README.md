# 碑铭逐行释读校样 · Lapidary Lines

一行里到底还能读出哪些字？用 Python 从 EpiDoc 的 edition 生成刻面和编辑读法，并沿证据清单回查每个补字或缺损。随附一份原创拉丁文、希腊文教学例碑，以及来自《罗马时期的的黎波里塔尼亚铭文》IRT 27 的短摘录。

## 从一行开始

在本目录运行。环境为 Python 3.10 或更新版本，自带库即可，终端使用 UTF-8 与等宽字体。

```sh
python3 lapidary.py examples/harbour.xml --out harbour-proof
```

找 `harbour/A` 第 2 行。刻面为 `◇CO NAVTA`，编辑读法为 `[PRO MAR]CO NAVTA`。在 `harbour-proof/marks.tsv` 中按 `row=2` 查找，可见 XML 第 12 行分别在 `w[1]` 与 `name[1]` 下补入 PRO 和 MAR。两处共享外层方括号，留存的 CO 接在右括号外。第 4 行的 ∅ 保留了连续的两个换行，B 面的 α 行用问号标出编辑试补。可直接打开 [例碑校样](evidence/harbour/proof.txt) 和 [原始标记清单](evidence/harbour/marks.tsv)。

```sh
python3 lapidary.py examples/irt27-excerpt.xml --out irt-proof
python3 lapidary.py examples/needs-review.xml --out review-proof
cat review-proof/diagnostics.tsv
```

第二个命令返回 1。第 7 行的异文选择和第 8 行的零数量缺损均需人工处理，左右的 A/B、C/D 仍可校对。换用自己的文件时，以新目录名运行。父目录须已存在。含多个 edition 时添加 `--edition XML_ID`。输出目录已存在、XML 破损或 edition 选择失败时返回 2；成功的完整投影返回 0。

## 四份可重开的文件

| 文件 | 读取方式 |
| --- | --- |
| `proof.txt` | UTF-8 并排纯文本。ROW 是记录序号，PART 为 edition 与嵌套 textpart 的标签路径，LINE 保留原始 lb 编号。 |
| `lines.tsv` | 每个 ROW 的源文件行号与起始元素地址。无 lb 的段落可按 ab 地址定位，行标为 ·。 |
| `marks.tsv` | 按行给出标记种类、该行的内容、XML 属性、起始行号及地址。跨 lb 的同一标记会在两行出现，同一地址可关联。gap 的 content 为显式单位注记。 |
| `diagnostics.tsv` | 需要人工释读的位置和原因。使用制表符分隔的标准 CSV 引号规则，属性字段是 JSON。 |

## 可读范围与符号

- 读取 TEI 命名空间下的 TEI/text/body，选取一个 `div type="edition"`。接受嵌套 textpart、ab 和 lb。正文外的翻译、评注不参与投影。
- 普通文本和 w、name、persName、placeName、num、seg、foreign、abbr、expan 的混合内容按文档次序读取。XML 空白折为一格，行首尾裁去。原文相邻字符保持相邻，不自动推断词界。XML 排版中有语义的空格需由录入者核对。
- `supplied reason="lost"` 的复原字只在编辑列出现，`◇` 代表一段已复原的缺损，此符号不计字数。相同确定性的相邻段允许合括号，包括显式词间空格。同一行的 `cert="low"` 显示为 `(?)`，medium 与 unknown 保留名称。high 或未标注时使用普通方括号。
- `unclear` 给每个尚可辨识的字母添加组合下点。已有下点保留一份，原重音保留。在 unclear 内按 Unicode NFD 规范排序组合符号，其他字形保持输入的 Unicode 形式。
- `gap` 的 reason 支持 lost、illegible，unit 支持 character、line。接受正整数 quantity（最多九位）、extent="unknown" 或一对 atLeast/atMost。precision="low" 显示 ≈。⟨lost 3 char⟩、⟨lost ? char⟩ 与 ⟨illeg. 1–2 line⟩ 的数量和单位各自可读；以行计量的缺损只记一处证据。
- `ex` 的字母用括号列于编辑栏；`choice` 仅处理一对内联 abbr/expan，分别选入两栏。普通标点来自录入文本。源地址使用同名兄弟的一基索引。未知元素及其整个子树统一留 `⟪review⟫`，包括 note 与未支持的 choice，用 diagnostics 回查。校样用途限于这套约定；出版社的伦敦式等版式、完整 TEI 校验及影像判读均超出当前范围。
- XML 输入限 8 MiB，拒绝 DTD 与过深树。工具会先在同一父目录写入并回读整套结果，最后发布目录。包含诊断的校样也有清单可查。

## 重跑验证

```sh
python3 -B -m unittest discover -s tests -v
python3 -B evidence/v0/probe.py
python3 -B evidence/compare.py
```

13 项测试覆盖尾文字、分段补写、空行、跨行标记、组合符号、两种缩写编码、校样回读、多 edition、错误输入和已有目录保护。另有五条可复算的微型对照，含纯文本控制。直接拼接 XML 在一条样本上匹配人工刻面目标，本工具的两栏在五条上均匹配。该计数只描述给定样本。[原始对照表](evidence/comparison.tsv) · [验证输出](evidence/test-run.txt)

立项承诺与初步实验在 [V0](evidence/v0/plan.md)，设计依据与版本边界在 [参照与迭代记录](RESEARCH.md)。
