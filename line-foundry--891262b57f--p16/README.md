# 行铸 · Line Foundry

排印工具开发者可输入一段英文和一个栏宽，比较全段优化和逐行贪心的断行结果。每行附原文区间、空格调整、可选连字符和费用明细。随附的排印室校样在 18 格宽时，全段代价为 **1699**，贪心为 **2849**。在第五行，贪心把 “an” 留在行末，全段优化把它移到下一行，使后续几行的右边距变化更小。这个数值衡量下文定义的目标函数。

## 运行与核对

在本目录运行。依赖为 Python 3.8 或更高版本的标准库。文件使用 UTF-8 编码，输入文件只读，结果写入标准输出。

```bash
python -B foundry.py examples/press-note.txt --width 18
python -B foundry.py examples/press-note.txt --width 18 --json > /tmp/press-layout.json
python -B foundry.py --help
python -B -m unittest -v
python -B probe.py
python -B experiment.py
```

省略文件名或指定 `-` 可从管道读取。可用 `--hyphen 45 --consecutive 160 --fitness-jump 70` 更改三项非负整数罚分。退出码 0 表示全段有解，1 表示给定栏宽无解，2 表示输入、选项或文件错误。例子和运行生成的 [预览](evidence/press-proof.txt)、[完整 JSON 证明](evidence/press-proof.json) 已随项目保存。

从 JSON 恢复输入或在回归测试中比较原文字节，可运行以下命令。

```bash
python -c 'import json,sys; p=json.load(open(sys.argv[1])); sys.stdout.buffer.write("".join(x["source"] for x in p["optimal"]["lines"]).encode("utf-8"))' /tmp/press-layout.json > /tmp/press-recovered.txt
cmp examples/press-note.txt /tmp/press-recovered.txt
```

## 看校样与按行数收版

若版面恰好剩 13 行，在同一份校样上运行以下命令。第一条会保留未限制行数的结果、贪心结果、全部可行行数的最低代价，以及指定行数的最优逐行证明。第二条将该解排成独立 SVG，可在浏览器中放大、检查或打印。所有文本在本地处理。

```bash
python -B foundry.py examples/press-note.txt --width 18 --lines 13 --json > /tmp/press-13.json
python -B proof.py /tmp/press-13.json --layout exact > /tmp/press-13.svg
python -B foundry.py examples/press-note.txt --width 18 --frontier
python -B frontier_experiment.py
```

| 总行数 | 最低代价 | 相对自由排版增加 |
| ---: | ---: | ---: |
| 11 | 不可行 | — |
| 12 | 1699 | 0 |
| 13 | 2108 | 409 |
| 14 | 2714 | 1015 |

本例的可行行数是 12 至 42。为加出一行，13 行方案保留第一段的 7 行，第二段从 5 行变成 6 行，在 “discre-” 后换行。蓝线宽度显示每个弹性空格占据的位置，细竖线标记栏的右边界。每行的 SVG 提示文字含完整原文片段；字形与弹性空格的 `data-source` 提供码点偏移，`data-x-quarters`、`data-width-quarters` 保存精确分数。固定宽度空白通过相邻字形的位置呈现。SVG 字形采用等宽字体。[12 行校样](evidence/v2/source-map.svg) · [13 行校样](evidence/v3/thirteen-lines.svg) · [完整行数代价表](evidence/v3/frontier.json)

`--lines N` 约束整份文稿，硬换行产生的空行也计入；只有空文档可以排成 0 行。负数是输入错误（退出 2）。给定行数不可达时退出 1，`exact.reason` 区分 `line_count_unreachable`（栏宽有解，可改选表内行数）与 `width_infeasible`（请查 `optimal` 中的原文区间）。`--frontier` 单独使用时只请求增加可行行数表。每行表项是**该行数下**的最低代价，因此可以比较增加、减少行数的影响。

行数模式把状态扩为「断点、松紧等级、已用行数」。硬断处重置行间代价后，用“之前 n 行的最低代价 + 本段 k 行的最低代价”更新 n+k 行最优解，回溯时恢复每段行数分配。若有 E 条可行边、B 个断点、L 个可能行数，单段行数模式的边扩展量至多 O(EL)，状态数 O(BL)，另含枚举候选的宽度检查。多段按两段可达行数集合做成对合并。超长文稿只需自由排版时可以省略行数选项。

## 文本与断点

- 每个可打印 ASCII 字符和固定的不换行空格 U+00A0 自然宽度为 4 个四分之一格。文本换行 LF、CRLF 是强制断点，两侧独立排版。末尾换行结束当前行，连续换行保留空行，空文件产生零行。
- 行内普通空格按字符计数，每个自然宽 4，可收至 2 或伸至 8。紧邻 U+00A0 的普通空格串保留弹性，同时禁止在该串断行。段首、段末的普通空格按原宽保留。选择在一串空格上断行时，整串从可见行末移除并归入上一行的 `source`。
- U+00AD 是作者指定的软连字符，两侧须为 ASCII 非空格可见字符。选择该断点时行末绘出一个宽 4 的 “-”，其余情况下隐藏。普通 ASCII “-” 是固定字符。遇到制表符、孤立 CR、其他字符或错误 UTF-8 时会给出诊断。
- 栏宽以整格输入。证明中的偏移按 Unicode 码点从 0 计，采用左闭右开区间。终端 `preview` 显示断行和连字符；分数空格宽度由 `glue_offsets`、`each_glue_quarters` 精确记录，例 `8/3` 表示每个空格占三分之八个四分之一格。每行有 `natural_quarters + adjustment_quarters + right_margin_quarters = 4 × width`。

## 目标函数

令自然行宽为 N，栏宽为 W，均按四分之一格计量，g 为可调空格数。过宽时均匀收缩，若 N−W > 2g 则此边不可行。普通非末行欠宽时均匀伸展，调整量上限为 4g，剩余量为右边距 m。段末或强制断行允许自然右边距，遇到过宽仍需收缩。比例 r 是有符号总调整量除以该方向的总容量，零调整取 0。

| 费用项 | 计算 |
| --- | --- |
| 行费 | 每行 10，空白强制行也计入 |
| 空格形变 | 80 × abs(r)³，舍入至最近整数，恰好一半向上 |
| 剩余右边距 | 普通行 3m²，段末或强制行 0 |
| 可选连字符 | 选中时默认 45 |
| 连续连字符 | 连续两行都使用软连字符时再加 160 |
| 行间松紧跳变 | 当前为普通行且等级与上一行相差超过 1 时默认 70 |

等级依次为紧 0（r < −1/2）、中 1、松 2（r > 1/2）。未填满的普通行等级为 3。强制换行重置前行状态。逐行贪心每次走到最远的可行断点，用同样的费用记账。全段算法在断点有向无环图上按源文顺序推进，对每个「断点、松紧等级」仅保留最小已知代价和前驱指针；断点自身确定上一行是否使用了软连字符。枚举了所有可行边，因此具有相同后续状态的较贵路径可以丢弃。等价路径按首次到达保留。宽度前缀和与空格位置索引避免逐边复制文本。若有 B 个断点和 G 个空格，最坏时间 O(B² log(G+2))，状态数 O(B)，一般栏宽会在最小行宽超过目标时提前停止。

## 需求、体验与先例

公开资料提供了已有排印工作流的证据。用户试验记录来自随附的校样操作和有穷枚举，尚未进行编辑访谈或读者主观偏好研究。校样作者可定位提前断开的原因、改变罚分重排，或将输出作为另一套排印实现的回归数据。

| 对照资料（2026-12-01 查阅） | 原资料中核对的内容 | 本工具的侧重和边界 |
| --- | --- | --- |
| [Knuth 与 Plass，Breaking Paragraphs into Lines，1981](https://gwern.net/doc/design/typography/tex/1981-knuth.pdf) | 正文提出 box、glue、penalty 和整段动态规划，算法章节描述松紧等级及相邻连字符代价。 | 保留邻行状态，自定义整数费用，输出逐项账目；等宽模型未实现原论文的全部 TeX 规则。 |
| [Unicode UAX #14，修订 57，§1](https://www.unicode.org/reports/tr14/tr14-57.html) | 规范确定候选断点，给定显示宽度之后如何选断点属于上层软件。 | 明确列出支持的断点和禁断范围。真实语言的分词、标点禁则、字形组合需要额外的断点和测量层。 |
| [Adobe InDesign，Set text composition](https://helpx.adobe.com/indesign/desktop/format-and-style-text/composition-and-text-wrapping/set-text-composition.html) | “Adobe Paragraph Composer” 与 “Adobe Single-line Composer” 两节解释一次编辑如何影响相邻行、间距和连字符。 | 提供同一段落、相同目标函数下的双份可读证明；未测量或仿真 InDesign 的实际字体与评分。 |

## 实验、验收与局限

- 核心试验覆盖 4 个词、词长 1/3/5、栏宽 5/6/7/8 的 324 个组合。遍历所有断点子集确定最小代价，与逐行贪心相比，317 次相同，7 次严格改善。宽 6 的 “a b c d” 为 30 对 34。[V0 原始结果](evidence/v0.json)
- 独立实现 `oracle.py` 直接从字符串枚举最多 14 个可选断点的所有子集，以有理数重算费用。正式比较包含 15 个固定样本及 640 个带种子生成的样本，动态规划与穷举逐例一致。生成组中 152 例无解、7 例最优路径不唯一、13 例贪心更贵。生成器覆盖固定空格、多空格、软连字符、强制 CRLF、罚分关闭和不同栏宽。[逐样本结果和生成组汇总](evidence/oracle.json)
- 使用 `python -B -m unittest -v` 验证输入文件无修改、管道与文件的一致性、原文字节恢复、费用加总、分数空格、禁断、重复同价路径、非法输入和不可行区间。JSON 中 `furthest_reachable_offset` 是无解段落内从段首能到达的最远起点（贪心报告其实际走到的起点）。`next_span` 给出从这里至下一个候选断点的原文，`minimum_next_line_quarters` 包含若选择软连字符时的显示宽度。
- 独立复查另行穷举 480 份随机文稿，并逐行核算输出。复查覆盖的 360 个可行案例、120 个无解案例、5 个并列最优案例均通过。V2 用标准库 `textwrap` 的固定胶宽工作流对照同一段校样：它把 “an” 留在第五行，弹性排版将其移至下一行。运行 `python -B compare_proofs.py` 可重现。两种工作流各自采用所列的宽度和断点假设。[独立复查](reviews/review_systems.md) · [固定与弹性对照](evidence/v2/fixed-space.txt)
- V3 用独立的整篇断点子集枚举器，将所有候选解按行数分组。220 份种子文档共得到 374 个可达行数，逐个核对成本、行数和原文恢复，另逐份检查一个不可达行数；53 份因栏宽无解，129 份含硬换行。SVG 回归测试从解析出的元素复核软连字符、XML 特殊字符、固定与弹性空格、字形位置和显示文本。[行数实验](evidence/v3/frontier.json)
- 宽度和费用都是可检查的模型假设。正文预览中的字母占一个显示格；比例字体、CJK、字形塑形和自动词典分词需要其他组件。极宽、极长的单个段落会增加二次候选数。输出代价对应当前配置，不能直接比较不同政策下的阅读舒适度。

代码、实验材料和示例文本采用 [MIT 许可证](LICENSE)。对照资料版权归各自作者所有。阶段与独立复查记录见 [STAGES.md](STAGES.md)。
