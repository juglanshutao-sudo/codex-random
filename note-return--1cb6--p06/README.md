# 注释归航 · Note Return

给 EPUB 编辑和无障碍质检人员的离线命令行。它列出每个已标记的脚注引用、读者跟随的目标，以及注释中的哪些链接可以把读者送回刚才的位置。两个章节共用一个注释时，第一处能回去，第二处仍可能走错。只验证文件和片段存在会漏掉这种情况。

## 用一本书试运行

需要 Python 3.9 或更高版本，仅用标准库。在本目录执行以下命令。

```bash
python3 note_return.py examples/workshop.epub
python3 note_return.py examples/workshop.epub --json > report.json
python3 note_return.py examples/corrected.epub --strict
python3 -m unittest -v
```

示例书《The Harbour Survey》有两章、一份现场笔记和可浏览的目录。第一、二章从不同位置引用同一则潮汐注释。练习版的浮标脚注回到了测深绳，第二处潮汐引用只能回到第一处，图表引用沿用失效的旧 ID，另有一处缺回链。下面的表可以作为人工核对清单。

| 正文 ID | 练习版应看到 | 编辑动作 |
| --- | --- | --- |
| tide-a | 第一处回到自身 | 保留 |
| buoy | 回到存在的 line，位置错误 | 将目标片段改为 buoy |
| line | 缺回链，建议 | 加上指向此处的回链 |
| tide-b | 共享注释只回到 tide-a，建议 | 在注释内加入第二处的回链 |
| chart | 注释中找不到 discarded | 改指 chart |
| local | 普通链接能回到同章的标记 | 保留；按需补充回链语义 |

修订版已应用上列动作。两本都是实际打包的 EPUB，生成源位于 `examples/make_books.py`。可编辑生成源后执行 `python3 examples/make_books.py` 重建。工具只读输入，报告写到标准输出。错误级别来自本工具的编辑规则；阅读系统的历史按钮、弹窗和朗读起点需要单独实测。

## 报告与退出码

JSON 用 `schema` 标记结构版本，`spine` 记录扫描顺序，`references` 按出现顺序逐项给出文件、源 ID、章内引用序号、标签、正文链接、回链证据和状态。每条链接保留输入的 href，解析成功时另列包内文件、解码后的片段。可用下面的命令提取需要修改的位置。

```bash
python3 -c 'import json; r=json.load(open("report.json")); print(*[(x["source_file"],x["source_id"],x["status"]) for x in r["references"] if x["level"]!="ok"],sep="\n")'
```

| 退出码 | 适用情形 |
| --- | --- |
| 0 | 无错误。默认情况下可带建议 |
| 1 | 存在断链或明确回到其他位置；使用 `--strict` 时，建议和覆盖提示也触发 1 |
| 2 | 无法完成读取或解析，例如损坏的 ZIP、OPF 缺失、XML 格式不合法。JSON 模式给出 error 字段 |

缺少回链按建议处理。发现已标记回链但其目标不存在，按错误处理。既有普通链接又可证实回到了原标记，显示为 `ok_unmarked_return`。共享注释只有其他合法引用的回链时，报告区分哪一处能返回。正文普通超链接没有脚注语义时不参与发现。

## 解析策略与覆盖范围

1. 从 `META-INF/container.xml` 读取默认 rootfile，按 OPF manifest 解析相对路径。按 spine 读取本地 XHTML，包含标为非线性的 spine 项。注释文件也可位于 spine 外的 manifest 中。
2. 扫描 XHTML 的 a，按空格分词识别 `epub:type="noteref"` 或 `role="doc-noteref"`。逐个解析引用与回链各自所在文档的相对路径、UTF-8 百分号转义和大小写敏感的 ID。
3. 在目标所属的脚注内寻找 `doc-backlink`、`epub:type="backlink"` 及实际回到引用的普通链接。以文档和片段共同标识位置。文件名、脚注编号和显示符号不参与匹配。
4. 遇到外部 URL、EPUB CFI 或带查询参数的地址，报告覆盖限制。无法唯一定位的 ID 不会拿第一项冒充命中。仅处理本地 ZIP 和 XHTML，单个 XML 上限 16 MiB，累计解析输入上限 128 MiB，ZIP 条目上限 50,000。多 rendition 只取首个包，带 base 的文档会中止并指明文件。

## 需求、参照和授权

DAISY 记录了缺少历史返回按钮的阅读器，以及多个引用都回到第一处造成的困惑。该知识库也说明了编者为多个回链提供有意义标签的困难。本项目的承诺是离线复核标记位置；回链文案是否清楚仍需编辑判断。[DAISY 回链说明](https://kb.daisy.org/publishing/docs/html/reflinks.html) · [DAISY 注释](https://kb.daisy.org/publishing/docs/html/notes.html)

| 对照项目 | 已有能力与本项目取舍 |
| --- | --- |
| EPUBCheck | 官方 EPUB 合规性检查，具备独立 CLI。编辑可先做全书校验，再读取本工具逐个引用的往返记录。[项目及 BSD-3-Clause 许可](https://github.com/w3c/epubcheck) |
| Ace by DAISY | 自动化无障碍检查配合人工评估。这里将单条引用的确切返程作为可人工复核的证据。[项目及 MIT 许可](https://github.com/daisy/ace) |
| Standard Ebooks Tools | 有 renumber-endnotes 和 shift-endnotes 等编辑命令。这里直接读取交付版 EPUB，支持任意源 ID，便于检查跨章和共用注释。[工具与许可](https://github.com/standardebooks/tools) |

负责人为 P06 项目作者。仓内脚本、文字、示例书均为本项目原创，使用 MIT 许可。没有引入对照项目的代码、书籍或图像。[本项目许可](LICENSE)

## 迭代证据

- **V0 核心试验。** 两章引用经过百分号转义的同一脚注。最小试验只改其回链，按文档和 ID 比较后，第一处与第二处的可返回状态从 true/false 变为 false/true。重跑 `python3 evidence/v0_probe.py`。[原始输出](evidence/v0.txt)
- **V1 端到端。** 引入 ZIP、container、manifest、spine、XHTML、两种报告和两本示例书。六项命令行测试通过；练习版六处引用中两处正常、两处建议、两处错误（退出 1），修订版六处正常（退出 0）。把浮标回链单独改回原位置，逐行比较只有 buoy 记录改变。此阶段的风险包括嵌套注释边界、目标标记与引用位置的等价判定。[练习版原始 JSON](evidence/v1.json)
- **V2 独立审查修正。** P05 在 V1 副本复现两处误判：正确回链掩盖同时存在的错误回链，内层注释的回链也被外层借用。现在按注释边界收集证据，并逐条验证所有显式回链；共享脚注的两个不同落点若属于同一特定注释，可识别为同组。新增三项回归，共九项通过。P05 独立重跑原始变体，分别得到 wrong_return 与 missing_return，严格模式均为 1；未改的修订版仍为 0。[复验输出](evidence/v2.txt)
- **V3 出版标记兼容性。** 在带 endnotes 语义的列表内，允许正文跳到某条笔记内部的标记，回链范围仍限于对应 li。若源 ID 放在只包住引用符号的行内元素或紧邻的内层 span，也可验证回到同一位置。普通段落 ID 不会被当作精确回到引用。零引用现在产生覆盖提示，严格模式退出 1。加入四项命令行回归，共十三项通过。
- **真实书源。** 独立下载 Standard Ebooks《战争与和平》源码（提交 f2f64ce），直接打包该项目 src 目录后运行，393 个 spine 条目内发现 137 处引用，137 处均精确返回。W3C 社区示例《Accessible EPUB 3》发行包的 22 个 spine 条目中没有真实的已标记引用，正文代码示例中的转义标记不会误计。此例在严格模式产生覆盖提示。两份外部书源没有随仓分发。命令 `python3 evidence/corpus_probe.py 源码归档.zip accessible_epub_3.epub` 可复验；源码归档 URL 若改用指定提交，源文件内容固定，归档字节哈希可随 GitHub 打包方式变化。[实测记录](evidence/v3.txt) · [固定源码](https://github.com/standardebooks/leo-tolstoy_war-and-peace_louise-maude_aylmer-maude/tree/f2f64ceefc9593ca956e2662e757be75eca30051) · [W3C 社区样本发行包](https://github.com/IDPF/epub3-samples/releases/download/20230704/accessible_epub_3.epub)

编者仍需人工复核两类情况：没有脚注语义的普通正文链接，以及只返回附近段落、需要读者自行搜索的设计。跨阅读器的朗读焦点、后退手势和弹窗行为尚未实机测试。项目不生成无障碍认证结论。
