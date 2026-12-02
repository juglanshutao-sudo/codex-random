# Ancestor Slots · 家谱重复祖先审阅

给一位起始人物，找出在其家谱中占据多个位置的人。每位重复祖先有两条可以回到原文件逐行核对的链。示例中，云帆在第 2 代出现两次，岸平分别在第 2、3 代出现一次。第 3 代本身没有重复，跨代清单仍能找到岸平。

## 从一份家谱开始

需要 Python 3.10+，只有标准库。在项目目录执行以下命令。输入为本地 UTF-8 GEDCOM 7 文本，接受 BOM、CR、LF 和 CRLF。

```sh
python3 -B ancestor_slots.py list fixtures/river.ged
python3 -B ancestor_slots.py report fixtures/river.ged R --depth 4
python3 -B ancestor_slots.py report fixtures/river.ged R --depth 4 --pedi all --json > report.json
```

将文件路径与人物 ID 换成自己的即可。ID 可以写作 `R` 或 `@R@`。缺少交叉引用标识的独立人物在 `list` 中以 `line-行号` 标出。ID 和行号只在当前文件版本内有效，可凭报告的 SHA-256 确认来源。[示例审阅文本](evidence/river.txt) · [示例结构化报告](evidence/river.json)

“位置”是一条由人物、家庭记录和家庭成员角色组成的路径。起始人物是第 0 代，表格从第 1 代开始。每代给出已知位置数、不同人物数和两者之差。未知人物不占已知位置。不同家庭即使指向同一人，也保留不同路径。在多组家庭的记录中，位置数可超过二叉家谱的理论值。

清单按路径总数降序排列，仅展示两条见证。同代重复给出两条不同路线；跨代重复优先展示最浅和最深的路线。每一步的 `L7/L44` 表示原文件第 7 行的孩子到家庭指针和第 44 行的家庭成员指针。角色 HUSB、WIFE 保留原文件用词。沿这些路径可以检查登记关系；它们本身不能证明遗传关系。

## 检查第 N 条路线

`report` 的清单先给出每代总数和两条样本。对其中某人物的某一代，可用 `trace` 直接翻查指定序号，无需先输出前面的路线。例如，下面的家谱在第 4 代有 8 条路通往 A4。

```sh
python3 -B ancestor_slots.py report fixtures/braided.ged R --depth 4
python3 -B ancestor_slots.py trace fixtures/braided.ged R A4 --generation 4 --ordinal 7
```

第 7 条经过 B1、B2、A3。序号从 1 开始，先按源文件的 FAMC 出现顺序，再按 HUSB、WIFE 顺序展开。总数与序号绑定同一源文件、起点、目标、确切代数和 `--pedi`。越界会显示该代的实际总数。加 `--json` 可保留每一步的子女、家庭、角色、PEDI、STAT 和来源行。若目标是起点本人，第 0 代只有一条零步路线。[第七条路线的实际输出](evidence/route-seven.txt)

## 选择家庭类型

| 参数 | 遍历的家庭记录 |
| --- | --- |
| `--pedi birth-or-unspecified`（默认） | PEDI 为 BIRTH 或缺失。若缺失且另有针对该家庭的 ADOP 事件，则排除。 |
| `--pedi birth` | 仅 PEDI 明写 BIRTH，即出生时登记的家庭结构。 |
| `--pedi all` | 含 ADOPTED、FOSTER、SEALING、OTHER 等已记录类型。 |

三种方式都跳过 STAT 为 DISPROVEN、CHALLENGED 或扩展状态的链接。没有 STAT 表示未记载。每组家庭分别出现在“家庭链接审阅”中，列出孩子、家庭、类型、状态、计入角色或跳过原因。缺失 PEDI 显示 UNSPECIFIED。OTHER 的 PHRASE 和收养事件中的角色选择也随项列出。有明确单方收养者时，ADOPTED 或无 PEDI 的联合家庭仅沿相应角色遍历。无角色限定时沿登记的家庭成员遍历。事件下单独出现的 FAMC 不创建人物的父母链接。

## 输入边界和故障定位

- 深度可选 0–128。程序先在该起点和关系范围可达的**整张图**上检查环，即使环在显示深度之外。发现环时返回 3，在标准错误打印带家庭、角色及行号的闭合链。互不相连的祖先图中的环不会影响报告。
- 文件读错、结构层级跳跃、相关引用悬空、重复标识或起点不存在时返回 2。相同子女对同一家庭的重复 FAMC，以及同一家庭两个角色指向同一人，要求先核对，避免计数含糊。合法报告返回 0，数据只写标准输出。
- 只有 INDI 直接子层的 FAMC 建立子女链接；仅有 FAM.CHIL 的单向记录会单独列为待核对，缺少反向 CHIL 的 FAMC 仍纳入并注明。家庭成员缺少相应 FAMS 反向指针时，提示中保留角色、人物与原家庭角色行号。FAMS 和收养事件 ADOP.FAMC 有非空悬空指针时，读取将指出出错的原始行。@VOID@ 表示未知。与路线无关的事件、扩展标签和媒体数据不参与计数。程序只校验读取路线所需的 GEDCOM 子集。
- 输入文件和可达图驻留内存。输出范围很大时可先减少代数。JSON 中的大整数保存为十进制 JSON 数字；在处理超过 2⁵³ 的路径数时请使用支持任意精度整数的读取器。

## 复现

```sh
python3 -B evidence/v0_probe.py
python3 -B evidence/compare_paths.py
python3 -B -m unittest discover -v
python3 -B ancestor_slots.py report fixtures/loop.ged A
```

最后一条预期退出 3，并指出 A→B→A 的家庭记录。历史验证和参照工具见 [迭代与来源](ITERATIONS.md)。
