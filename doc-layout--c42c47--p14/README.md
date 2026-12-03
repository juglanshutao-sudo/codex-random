# 折在哪里 · Doc Layout

宽度从 6 改成 7，为什么一对参数从两行变成了一行？这个命令行工具接收带标签的文档树，同时给出排版结果和每个组作出选择时看到的第一个障碍。格式器作者可以用单列差异建立回归样例。

直接打开 [三组实际命令的输出](examples/worked-session.txt)。第一例在第 2 列进入参数组，余 5 列。参数 `aa bb` 正好占五列，但组外的 `)` 将占第 7 列；当页宽为 6，它迫使组内的空格变成换行。

## 自己运行

需要 Python 3.10 或更高版本，只用标准库。在项目目录执行下列命令。输入文件只读，输出写到标准输出。

```sh
python3 doclayout.py examples/closing-suffix.json -w 6,7
python3 doclayout.py examples/report-call.json -w 48,49,53,54 -g json-args
python3 doclayout.py examples/nested-list.json -w 1..60 -f table
python3 doclayout.py examples/report-call.json -w 49 -f text
python3 doclayout.py - -w 12 -f json < examples/nested-list.json
```

`trace` 给出逐行排版、选择及越界位置。`text` 原样输出单宽度文本，末尾只保留文档自身的换行。`table` 仅显示首个采样宽度和状态变化处；给出连续宽度才能定位逐列临界点。`json` 含 `schema`、各宽度的 `results` 和状态变化 `changes`。用 `-g ID` 检查一个组时仍保留整篇排版及全部实际越界。`flat*` 表示继承父组的平铺模式。导出时可用临时目录避免覆盖已有文件。

```sh
out=$(mktemp -d)
python3 doclayout.py examples/nested-list.json -w 1..60 -f json > "$out/layouts.json"
python3 -m json.tool "$out/layouts.json" | head -40
```

Python 调用方可直接使用 `from layout import parse, render`，把解析好的 JSON 值传入 `parse`，再用 `render(doc, width)` 获取单宽度字典。

## 写一棵树

每个节点都可带唯一的可打印字符串 `id`。省略时采用树上的 JSON Pointer（从 `#` 起始）。需要在编辑树后保持标签稳定时，请显式设置 `id`。

| 节点 | 字段 | 行为 |
| --- | --- | --- |
| `text` | `s` | 原子原样输出，支持空串与 ASCII 空格至波浪线 |
| `concat` | `items` | 从左到右拼接，可为空列表 |
| `line` | — | 平铺输出一个空格，断行输出换行与当前缩进 |
| `softline` | — | 平铺输出空串，断行同上 |
| `hardline` | — | 强制换行，包含它的组无法平铺 |
| `nest` | `by`, `doc` | 在子树内把后续换行的缩进增加指定空格数 |
| `group` | `doc` | 优先尝试平铺，失败时在断行模式展开，子组重新选择 |

初始模式为断行，缩进为零。换行立即输出当前缩进，包括连续换行和文末。每个 `nest.by` 接受整数 0–512，树深度最多 150，节点数最多 50000。CLI 每次接受最多 200 个不同宽度（1–10000），升序去重。文本按 ASCII 字节计列。

## 读见证

组的 `line,column` 是当前光标的位置，行列从 1 起；`remaining` 是该行还可容纳的字符数。`witness` 只记录独立尝试；继承模式时为 null。试排先展开当前组，再沿尚未输出的后缀扫描到首个换行、越界字符或文末。候选内部的子组随之平铺，尚未决定的后缀组可在其首个断点终止测量。

| 见证 reason | 可以据此定位的事实 |
| --- | --- |
| `overflow` | `source` 的字符将越过最大宽度；`scope` 标出 `group` 或 `suffix`；`token_start` 是标记的首列，`token_offset` 从 0 起 |
| `hardline` | 候选内遇到强制换行，给出来源和将换行的光标列 |
| `newline`, `end` | 当前首行成功，以后缀换行或文末结束；`column` 是终止时的下一可写列 |
| `already_overfull` | 进入组前本行便已越界，见同一行的 `overflows` |

试排见证描述一个**假设布局**。实际输出的 `overflows` 按标记给出结束列和首个越界列。`kind=atom, intrinsic=true` 表示文本原子独占空行也放不下；已有文本或缩进挤出的原子可能是 `intrinsic=false`。过宽缩进有独立的 `indent` 类型。长词不会被自动拆开。

## 来源、需求和实验

2026-12-03 通过 HTTPS 读取以下三份原文。PDF 转文本核对公式或问题定义，手册核对接口描述。具体本地对照可按下面的命令复查。

| 参照 | 原文观察 | 本项目中可验证的选择 |
| --- | --- | --- |
| [Wadler，A prettier printer](https://homepages.inf.ed.ac.uk/wadler/papers/prettier/prettier.pdf) | `group x = flatten x <\|> x`，`better w k` 检查候选第一行，`fits` 在换行处结束 | `closing-suffix.json` 给出外部后缀导致溢出的标记与列；此实现另有不可消去的 hardline |
| [SML/NJ，The PRETTYPRINT signature](https://smlnj.cs.uchicago.edu/doc/Compiler/pages/prettyprint.html) | 顶层值显示和编译器错误消息使用可嵌套、可偏移的块与断点 | `nested-list.json` 可对照各层缩进；本工具用持久 JSON 树与显式 group，未提供 SML 流的安装接口 |
| [Porncharoenwase 等，A Pretty Expressive Printer](https://sorawee.github.io/pretty-expressive-oopsla23-artifact/full-paper.pdf) | 文档语言包含显式选择，可按代价函数选择布局 | `table` 可复读局部首行选择的临界宽度；不提供任意选择与全局代价优化 |

手册中的打印器用途是直接观察。作者需要追查“哪一个后缀造成折行”是根据该用途作出的设计推断，尚无用户访谈。真实输入样本 `report-call.json` 来自本工具正在执行的 Python 序列化调用；验证脚本用 Python AST 在源文件中定位原句，并重新解析七种宽度的输出。两种列表、后缀反例和生成语法均为本项目原创；外部文献仅链接，不随软件再分发。版本与授权见 [LICENSE](LICENSE)。

**先验与基线。** 假设只计算组自身长度会在同一行还有后缀时作出错误选择。以宽度 6 的 `(aa bb)` 为最小反例，组自身基线计算 `len("aa bb") <= 5` 为真；实际首行长 7。输入树、固定宽度网格和固定随机种子是控制变量，比较项是文本字节、每组模式与入组行列。任一字节、决策、坐标或临界表条目不匹配即失败。

**V0。** 实现基础解释器与带来源的试排；实跑 6/7 列反例，保存 [原始逐列见证](evidence/v0.json)。这一阶段只校验最小反例。

**V1。** 增加多宽度 CLI、数据导出、嵌套调用/列表和独立慢速预言机。预言机枚举所有组的合法 flat/break 赋值，直接构造字符串，再按源码顺序选取能容纳首行的平铺变体。测试穷举 108 棵限定文法的小树，加上 400 棵固定种子树，枚举出 1388 种合法布局，在宽度 1–12 进行 6096 次比较。另将三套实例从 CLI 输出到临时文件、关闭并重读，对照宽度 1–60 的文本、每组坐标及变化表。边界包括强制换行、空文档、兄弟组、不可拆原子、过宽缩进和已有溢出。详见 [原始实验结果](evidence/v1.json)。

```sh
out=$(mktemp -d)
PYTHONDONTWRITEBYTECODE=1 python3 tests/v0.py > "$out/v0.json"
PYTHONDONTWRITEBYTECODE=1 python3 tests/verify.py > "$out/v1.json"
cmp "$out/v0.json" evidence/v0.json
cmp "$out/v1.json" evidence/v1.json
```

当前边界是可打印 ASCII 与文档树。大量重叠组可能重复扫描同一后缀，运行时间可随节点数呈二次增长；未对生产级大型文档做吞吐基准。预言机的布局枚举仅适合小树。
