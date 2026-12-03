# 岸灯合订本 · Gemtext Folio

将本地 Gemini 胶囊里的文章编成一本 EPUB 3 电子书。作者挑选篇目并决定阅读顺序，读者可以在断网时从目录跳到小节，也可以沿着原来的链接来回翻阅。

**直接打开** [《海雾电台夜班记》示例 EPUB](example/fog-radio.epub)。它收录三篇原创值班手记。试着从开篇点进「两次回声」，再从堤边记录回到值班室。源稿和清单在 [example](example/)。

在本项目目录运行，使用 Python 3.10 或更新版本，只依赖标准库。

```sh
python3 folio.py build example/folio.json fog-radio.epub
```

生成的文件在当前目录。仅检查源稿时运行 `python3 folio.py check example/folio.json`。检查与出版共用同一套解析和校验。错误写到标准错误流，退出码为 1。例如 `night/index.gmi:13: heading #雾笛 does not exist in 'index.gmi'`。改正后运行同一条命令即可。新书通过完整校验并写完后才会原子替换同名输出。

## 编自己的书

复制 [示例清单](example/folio.json)。文件和章节源稿采用 UTF-8，`chapters` 的顺序就是书中的顺序。

| 字段 | 填写方法 |
| --- | --- |
| `title`、`language` | 书名和语言，如 `zh-Hans`、`en`。语言写入书目及各 XHTML 页。 |
| `origin` | 胶囊所在的 Gemini 源，如 `gemini://fog.example`。可指定端口，默认 1965。 |
| `modified` | 本版源稿修订的 UTC 时间，形式为 `2026-12-02T00:00:00Z`。明确指定使重跑时的书目保持一致。 |
| `chapters` | 相对胶囊根目录的 .gmi 文件名数组。填实际文件名，包括空格和 Unicode。 |
| `root` | 可选。胶囊根目录，默认清单所在目录。所有文件都必须位于该目录树内。 |
| `author`、`contents_label` | 可选。作者名及目录标题，目录标题默认使用 Contents。 |

相对路径按**来源章节所在目录**解析。以斜线结尾的路径查找对应的 `index.gmi`。跨目录、绝对路径、同源 Gemini 地址和显式默认端口均可使用。百分号编码按 UTF-8 解码。未入选的本地章节和不存在的锚点都会给出来源行号。同源带查询串的动态页面需要先整理成静态章节。不同源的 Gemini 链接，以及 HTTP(S)、Gopher 和 mailto 链接保留在正文，打开时取决于阅读器的协议支持。

标题生成稳定锚点，这是本工具约定：标题采用 Unicode 大小写折叠并规范为 NFC（如 Straße → strasse，链接可写 #straße），字母、数字、下划线保留，其他连续字符变成短横线，重名追加 `-2`、`-3`。空结果用 `section`。例如 `## 两次回声` 可用 `#两次回声` 引用。正文逐行处理，同类连续列表项和引文采用语义元素。预格式区保留缩进、空格和伪装成链接的代码，起始围栏的说明显示为图注。章节标题取第一条标题，无标题时使用文件名。目录嵌套体现源标题级别，章节项省去重复的首个一级标题。

使用相同的源稿、清单和运行环境可生成相同字节。EPUB 包含所有正文和样式，无需在线加载资源。出版范围限于 UTF-8 Gemtext 章节，不处理远程抓取、二进制附件、表单交互或模板插值。视觉和辅助功能语义取决于输入质量，实测见下文。

## 为什么选择这个工作流

2026-12-02 查看了两份作者公开的实际工作流。已有转换脚本从一个在线 Gemfeed 收集文章，需要编辑脚本里的常量。另一款供 KOReader 使用的插件明确为离线阅读提供缓存队列，作者报告在 Kobo Glo HD 上测试。由此推断，本地源稿的作者可能愿意直接生成可传给读者的单文件，省去联网抓取或要求读者安装插件的步骤。没有用户访谈或采用人数调查。[转换工具 README](https://github.com/eapl-gemugami/capsule-to-epub) · [KOReader 插件说明](https://repo.or.cz/gemini.koplugin.git)

| 实际查看的参照 | 对应取舍及验证 |
| --- | --- |
| [Gemtext 0.24.1 格式规范](https://geminiprotocol.net/docs/gemtext-specification.gmi) | 读了行类型、围栏状态、空行和替代文字规则。逐行呈现并保留预格式内容，在章节外增加出版级目录。 |
| [W3C EPUB 3.3](https://www.w3.org/TR/epub-33/) | 查阅容器、mimetype、manifest、spine 与 navigation 要求，用 EPUBCheck 校验真实归档。只实现文字型 EPUB。 |
| [Pandoc 制书教程](https://pandoc.org/epub.html) | 读了按章节顺序出版的示例，并用 Pandoc 3.1.11.1 重开本工具生成的书。Folio 增加 Gemini 源和目录别名解析，格式范围仅限 Gemtext。 |
| [KOReader Gemini 插件](https://repo.or.cz/gemini.koplugin.git) | 阅读了设备、缓存和兼容性文档。Folio 将出版物交给通用 EPUB 阅读器，当前仅经软件回读，未在实体设备上测试。 |

## 实测与复现

```sh
python3 -B -m unittest -v
pandoc -f epub -t plain --wrap=none example/fog-radio.epub
```

第二条命令用来独立回读，运行出版工具时无需 Pandoc。可下载 [W3C EPUBCheck 5.3.0](https://www.w3.org/publishing/epubcheck/releases/) 后执行 `java -jar epubcheck.jar example/fog-radio.epub`。示例为 0 错误，保留的外部 Gemini 地址触发一条未注册 URL scheme 警告 HTM-025。[示例 EPUBCheck 输出](evidence/example-validation.txt) · [Pandoc 回读全文](evidence/reopened.txt)

还用 Lagrange 浏览器仓库的三份原始 Gemtext 资源运行了同一条出版链。共 330 行，生成三章、32 个标题，EPUBCheck 返回 0 错误、0 警告。以下命令可在空目录复核，替换第一行的路径即可。联网步骤仅用于下载固定版本的测试输入。[上游固定版本](https://github.com/skyjake/lagrange/tree/0203bbf3b9bdd46aabc52e556191c2ab45e75f52/app/res/about) · [源文件哈希与验证输出](evidence/upstream-validation.txt)

```sh
folio_dir=/absolute/path/to/gemtext-folio--4877--p05
base=https://raw.githubusercontent.com/skyjake/lagrange/0203bbf3b9bdd46aabc52e556191c2ab45e75f52/app/res/about
for page in web licenses lagrange; do curl -fLO "$base/$page.gmi"; done
cp "$folio_dir/evidence/upstream-manifest.json" folio.json
python3 "$folio_dir/folio.py" build folio.json lagrange.epub
```

| 轮次 | 目标及实际变化 | 结果及剩余项 |
| --- | --- | --- |
| V0 | 单独构建 URL 解析器及离线章节目录，先检验路径、同源端口、目录别名、编码和锚点。 | 16 个链接断言分属两组测试，全部通过。此时没有 EPUB。见 [V0 输出](evidence/v0.txt)。 |
| V1 | 接入清单、Gemtext 状态解析、分层目录、ZIP/OPF、命令行检查及原子出版。原创三章构成循环链接，另加上游真实资源回读。 | 6 组测试通过，覆盖输出重开、可重复生成、错误后恢复、越界输入、语义和目录目标。实体墨水屏与屏幕阅读器尚未实测。见[测试输出](evidence/tests.txt)。 |

负责人为本批 P05，批次 `20261202-4877b1d2b9`。本目录收录的实现和示例由项目原创，按 [MIT 许可证](LICENSE) 提供。上游 Lagrange 源文件与校验器仅用于验证，各自保留其许可证，发行目录不收录其实现或验证输入。

V2 根据独立审阅修正三项编辑场景。重复的清单字段会使读稿失败，外部链接的端口须为有效端口，自然书写的 Unicode 标题片段可以定位到规范锚点。已重跑原测试和三个回归情形。[回归记录](evidence/v2-regression.txt)

V3 新增出版前链接清单。运行 `python3 folio.py links example/folio.json`，逐条检查源章、行号、标签、原网址、最终阅读地址及是否需要离线设备访问外部网络。清单使用编译器实际写出 XHTML 的同一次链接解析。本书的源行号、目标及标签已经逐项与成书内容核对，EPUB 字节与原版一致。[示例清单](evidence/link-map.json)

[独立初审、终审及受审提交](reviews/README.md)
