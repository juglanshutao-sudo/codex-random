# Strata Witness · 地层关系复核台

发掘结束后，资料员要把各探方的层位表、剖面图及现场草稿整理成一份 Harris 矩阵。这款离线 CLI 从带出处的 CSV 找出互相矛盾的记录，展开到实际层位号与原行号，让资料员拿着证据回查纸档。输出同时保留完整原表和可继续检查的无环矩阵。

## 用河湾探方走一遍

依赖 Python 3.9+ 标准库，实测 Linux / Python 3.12.14。下列命令在本项目目录运行。每次导出使用一个新的目录。

```sh
python -B strata.py examples/riverside.csv --out riverside-draft
cat riverside-draft/review.txt
python -B strata.py examples/riverside-checked.csv --out riverside-signed
python -B -m unittest -v
```

1. 打开虚构的河湾探方记录。T1 的旧地表上有两处沉积，其上共有一道踩踏面。T2 的同一回填分三格记录。T3 的草录箭头与两张层位表冲突。T4 有一个尚无已知时序的柱洞。
2. 第一条命令返回 **1**，生成可交回现场的检查包。在第 11 行找出草录 M2，再依第 9、10 行回查剖面 S8、S9。三条断言无法同时成立。T3 的一条外接表土关系暂缓，T1 仍可送审。第 6 行的跨层关系可由第 2、4 行替代。
3. 查看原始剖面和照片后，在**新副本**登记校对人、日期与依据。示例复核单 Q2 与 Q3 演示把误抄的 M2 改为等同、把 M3 的方向倒正。两项决定均为教学案例，程序不能裁定哪张原始表正确。运行第二份 CSV，返回 **0**，其中 T3 草录成为一条有来源的冗余边。
4. 将检查包与原始资料的编号一同归档。审查历史可在 [实际终端记录](evidence/cli-v1.txt) 和 [首轮原样检查包](evidence/field-audit) 核对。可选 Graphviz 命令 `dot -Tsvg riverside-signed/matrix.dot -o matrix.svg`，图中早层在下，箭头从早到晚。同一水平位置仅为排版。

## 用层位总簿核对漏号和错号

现场总簿和关系抄表分别录入时，一个数字错位就可能凭空造出独立层位。附上总簿后，工具逐条核对两端编号；同时把仅见于总簿的登记项带入矩阵，不推断它与其他层位共期。

```sh
python -B strata.py examples/cross-reference-error.csv --register examples/context-register.csv --out register-check
python -B strata.py examples/riverside-checked.csv --register examples/context-register.csv --out register-check
python -B strata.py register-check/input.csv --register register-check/register.csv --out register-replay
```

示例首次遇到不在总簿中的 T1-810，返回 2 并指出关系表第 2 行，未生成目录。资料员可据“东剖面 S3 格 4”核对原件；河湾复核副本对应的正确编号为 T1-081。第二次接受 14 个已登记的编号。其中 T5-041 只在总簿第 15 行出现，文本列出其出处，图中作为独立节点保留。第三次从检查包内的两份原表重建，本批核对了全部五个文件均逐字节相同。[总簿示例](examples/context-register.csv) · [完整终端记录](evidence/cli-v3.txt)

总簿为 UTF-8 CSV，表头必须有 `context,source`，允许附加说明列。编号须唯一；重复编号会报告两处物理行号。请提供覆盖整个本次关系表的总簿；部分探方目录需先与相应关系分表对齐。在尚未整理关系时，也可提供仅含表头的关系 CSV 和有记录的总簿。检查包另存 `register.csv`，JSON 中的 register 包含原始字段、行号、独立登记项及档案哈希。

## 录入及退件

UTF-8 CSV，可有 BOM。必填表头 `left,relation,right,source`，顺序自由，其余列（如 observation）原样保存在 JSON。编号区分大小写、保留前导零，首尾空白去除，多个探方请使用含探方前缀的唯一编号。每行声明一个有出处的断言。来源可以是层位表的格号、剖面图号或现场草稿页号。

| relation 可用词 | 从 left 读到 right |
| --- | --- |
| before、earlier than、below、早于 | 左早右晚 |
| after、later than、above、晚于 | 左晚右早 |
| equal、equals、same as、等同 | 明确证成原属同一层位或界面 |
| context、登记 | 仅列入目录，right 留空 |

above/below 按本地登记的地层先后约定使用。只知道空间高低时不能用作时序断言。共期、猜测等同或功能相似都不足以合并。无关系的两组可独立出现在图中。保留输入的双向措辞与全部独立出处；第一个物理行号引用整个 CSV 记录，跨行引号文本另带末行号。

退出 **0** 表示输入已处理且没有逻辑闭环；**1** 表示有争议但检查包已生成；**2** 表示输入或写出失败。试运行 `python strata.py examples/unresolved-term.csv --out unresolved` 会指向第 2 行未知术语。请对照现场定义，在新输入中明确编码。已有输出目录拒绝覆盖，新目录的父目录须存在。

## 怎样读结果

- `input.csv` 是收到的字节副本；`audit.json` 记录 SHA-256、每行原字段、实际行号及解析后的方向。groups 以组内字典序最小的编号作代表，只有明确等同的记录才合并。
- 并查集合并后用强连通分量找环，组内任何严格先后自环亦构成矛盾。每条 disputed 原始时序记录都有一条以它开头的闭合证据。每次行间转接均使用实际编号，包含所需的双向等同记录。广搜在固定起始记录下取剩余步数最短的一条，同长度按 CSV 行序。
- 争议组以及接到它的边退出简化图，边界边标为 withheld。其余层位组成诱导无环图。沿拓扑序检查同一节点的各后继，若已有更早的后继可达则标为 redundant。每条冗余原始记录的替代路径仅用最终保留的严格边及等同记录。重复出处并列在同一条组边的 lines 中。
- `matrix.dot` 仅绘制保留边和独立层组。文本及图形对包含等号、引号等符号的原编号加引号，单一编号 `"A = B"` 与合并层组 `A = B` 可直接区分。被移出的组和外接边仍在 JSON 与 `review.txt`。无环仅表明这些输入相容；欠记录、共同年代、绝对年份、较弱的相关性均须另查。密集冲突网逐行出证会产生较大的报告。

## 需求与三个参照

- AG2GP 的档案核对流程要求查唯一层位号，交叉核对表、图、草稿，并保存原始状态。此工具把复核链落实到原始字节、原行号和具体表单；照片与纸本仍须人工调阅。[Check Stratigraphic Relationships & Correlations](https://archgoodpractice.com/check-stratigraphic-relationships-correlations/)
- Keith May 讨论跨表单整合相对时序以及仅留图像对档案复用的局限。因此图旁还输出机器可读的来源记录；当前范围限于严格先后和原属一体，未编码分期或时间重叠。[Internet Archaeology 55，§§1–3](https://intarch.ac.uk/journal/issue55/8/full-text.html)
- Harris 作者网站说明地层序列如何表达相对时间，并同时涉及堆积及界面。这里可登记柱洞等界面实体，在图中保持相对先后；空间剖面与实体几何仍以现场图为准。[What Is the Harris Matrix?](https://harrismatrix.com/)

三个来源均经在线阅读。需求依据来自公开实务指南，尚无真实项目用户试用。本项目中的河湾资料、代码和测试均为本批原创；未包含参照作品的文字或图像。此目录无另附的开源授权声明。工具为 Python 标准库、Graphviz DOT 输出、命令行及公开资料查阅。负责人 /root/p08。阶段记录见 [iterations.md](iterations.md)。
