# Page Crosswalk · EPUB 纸页索引

老师指定阅读纸书第 172 页。编辑可以用 Page Crosswalk 找到 EPUB 中对应的锚点，也可以把学生手里的章节锚点反查回该版本的页码。工具读取 EPUB 3 导航文档的页码表、正文中的语义分页标记和分页来源元数据。两个来源出现分歧时保留双方的证据。

**运行条件**　Python 3.10+，使用标准库。命令从本目录运行。程序在本地读取 ZIP 成员，输入 EPUB 保持只读。项目负责人为批次 P05，目录为本 README 所在目录。

## 先试一次

原创样书生成器包含罗马页码、带空格和井号的文件名、同一章节的两个分页点。以下命令适用于 Linux、macOS 和 Windows 的常用终端，临时文件可写入你自己的工作目录。

```sh
python examples/make_book.py field.epub
python cli.py page field.epub iv
python cli.py locate field.epub 'Book/text/Bay%20%231.xhtml#gauge'
python cli.py index field.epub --format csv > pages.csv
```

第一条查询得到 `Book/text/Opening.xhtml#iv`。反查潮位尺段落返回第 1 页，依据为同一文档中最近的前置页界。电子地址从容器根开始，路径中的井号编码成 `%23`，真正的片段用 `#` 隔开。

制作一份有五类问题的校样，再导出可交接的报告。

```sh
python examples/make_book.py proof.epub --faults
python cli.py audit proof.epub --format json --fail-on never > findings.json
python cli.py page proof.epub 1
python cli.py index proof.epub --format csv > proof.csv
```

纸页 1 会列出两个位置，退出码为 4。打开书稿对照两处标记。校样把正文页 2 错写成第二个“1”，另有页码链接指向缺失的 ID。修订后重新导出 EPUB，再运行 `audit`。[校样报告](evidence/proof-audit.txt) · [实际导出 CSV](examples/proof-crosswalk.csv)

## 命令和解释

| 命令 | 读者可以做什么 |
|---|---|
| `page BOOK LABEL` | 精确查找页码表或正文标记中的标签。保留大小写、前导零、罗马数字和复合标签。 |
| `locate BOOK PATH[#ID]` | 从文档起点或指定元素按 XML 文档序反查。报告精确页界或同一文件内先于目标的最近页界。 |
| `index BOOK --format text/json/csv` | 输出全部导航行，再依书脊顺序输出漏列的正文标记。JSON 保留来源、章节、状态、原始 href、零起始元素序号、文件和数字版 URI。 |
| `audit BOOK --fail-on error/warning/never` | 查看具体位置、问题及编辑动作。默认发现错误时退出 1。其余命令支持文本和 JSON。 |

`matched` 表示链接与同位置的语义标记标签相同。仅有可用导航目标记为 `list-only`，比方说出版社以章首代替精细页界。漏列的语义标记记为 `marker-only`。冲突标签和重复标签供人工判定。缺失目标记为 `unresolved`，超出支持范围的 EPUB CFI 片段记为 `unchecked`。同一页可以有多条出版方提供的线索。

退出码分别为 0 成功，1 达到审查阈值，2 输入或参数异常，3 无可用匹配，4 有歧义或标签冲突，5 查到了标签但目的地无法解析。JSON 输出可用于构建流程。把 `audit` 与查询结合使用，可识别损坏的脊项造成的不完整范围。

## 使用边界

处理默认的第一个 rendition、包内 XHTML/SVG 文件、普通元素 ID 及 EPUB CFI 点。支持文档内路径、从包经书脊指向正文的单次跳转、元素 ID 断言、UTF-16 文本偏移和简单的前后文断言。XML 遍历顺序用于比较同一文档的锚点，元素序号可用于定位原始文件。反查只使用当前文件的页界，防止缺少分页信息的下一章沿用上一章末页。章节上下文为最近的前置标题。可信纸本版本需对照报告中的分页来源；来源缺失或写作 `none` 时应向出版方核实。无法从重新流排后的屏幕推算纸本版次或未标注的纸页。

配有 DRM 的正文、CFI 范围/侧偏/转义断言、脚本生成的分页和浏览器解析的嵌套基址有独立的解析语义；适用输入为可直接读取、按文件相对路径引用的 EPUB。资料不含逐页标记时，前置页界表示目前掌握的最近锚点。工具会保留空列表、歧义和缺失证据。每个 XML 成员上限 24 MiB，累计 XML 读取上限 96 MiB。

## 需求与参照

- 瑞典无障碍媒体机构 MTM 的用户在 Thorium 工单中提出，学术读者需要把当前位置换算为可引用的纸页，还需要核对纸本来源。查阅了原始提案及操作路径。大学图书馆也记录了 EPUB 位置与课程阅读清单页码难以对齐的情况。[Thorium 工单 #3449](https://github.com/edrlab/thorium-reader/issues/3449) · [Charles Sturt University 图书馆指南](https://libguides.csu.edu.au/ebookguide/using)
- **Thorium Reader** 的桌面导航通过出版方提供的印刷分页跳转，未声明时可能为空。查阅了阅读指南的 Navigation 小节。本项目进一步提供可导出的双向证据表。[Thorium 阅读指南](https://support.thoriumreader.com/hc/en-us/articles/26749951794460-Reading-Desktop)
- **WordToEPUB** 有多种分页输入。查阅了该工具对排版页与纸本页保持对应的示例及“同班翻到第 55 页”的使用情景。我们保留源标签及其版次，人工确认与印本对应。[WordToEPUB 分页指南](https://daisy.org/guidance/info-help/guidance-training/daisy-tools/different-ways-to-include-page-numbers-in-wordtoepub/)
- **IDPF EPUB 3 Samples** 的 Children's Literature 样书把 92 条页码与目录、地标写在同一个导航文档。下载并运行了真实发行文件，独立逐条核对目录中的页码与正文标记并保留哈希。[样书目录](https://idpf.github.io/epub3-samples/30/samples.html)
- **DAISY Accessible Publishing Knowledge Base** 展示了可见文本与 `aria-label` 等标记方式、以章首为目的地的页码表和新版/旧版分页来源元数据。按页码表的实际先后保留列表；数字版位置向后回跳时给出信息提示，供编辑确认版次之间的编排差异。[页码表](https://kb.daisy.org/publishing/docs/navigation/pagelist.html) · [分页标记](https://kb.daisy.org/publishing/docs/navigation/pagebreaks.html) · [分页来源](https://kb.daisy.org/publishing/docs/navigation/pagesrc.html)

## 验收与复现

验收覆盖双向定位、纸页标签保真、缺失与歧义、容器路径解析、校样修订、机器可读导出重开、实际样书。预期结果在 [迭代记录](evidence/stages.md)。运行 `python -m unittest -v` 可在本地重建案例。使用官方样书复查运行结果：

```sh
curl -fL -o childrens-literature.epub https://github.com/IDPF/epub3-samples/releases/download/20230704/childrens-literature.epub
python evidence/idpf_probe.py childrens-literature.epub
python cli.py audit childrens-literature.epub
python cli.py page childrens-literature.epub 172
python cli.py locate childrens-literature.epub 'EPUB/s04.xhtml#pgepubid00503'
```

官方样书单独下载。校样和程序均为本项目原创。

## 比对同一版内容的两种分页技术

IDPF 的 Georgia CFI 版本用段落中的字符位置表达页界；另一版本用正文标记表达同一位置。实测 752 至 758 共七页，逐一核对目标处接下来 40 个归一化字符，并反查纸页标签。两种编码均可在普通查询入口使用。[配对验证结果](evidence/v3-georgia.json) · [CFI 规范](https://idpf.org/epub/linking/cfi/epub-cfi.html)

```sh
curl -fL -o georgia-cfi.epub https://github.com/IDPF/epub3-samples/releases/download/20230704/georgia-cfi.epub
curl -fL -o georgia-marked.epub https://github.com/IDPF/epub3-samples/releases/download/20230704/georgia-pls-ssml.epub
python evidence/georgia_pair.py georgia-cfi.epub georgia-marked.epub
python cli.py page georgia-cfi.epub 754
```
