# 笔记本插图落盘

给课程作者和排版人员的离线命令行工具。它将 Jupyter 讲义导出为一份 Markdown，连同插图文件和逐图来源清单一起移交。两段讲义可以各自粘贴一张名为 `image.png` 的图。输出图片按内容摘要命名，各单元仍对应自己的图。

[看导出的降温讲义](demo/lesson/book.md) · [逐图清单](demo/lesson/manifest.json) · [真实回归样本的复验结果](evidence/v3-real.json) · [HTML 图片重开记录](evidence/v3-html-real.json)

## 运行与交付

需 Python 3.10+ 和 PATH 中的 Pandoc 3.1.11.1。已在 Linux、Python 3.12.14 上验证。主程序与离线测试仅用 Python 标准库。Linux 需 libc 提供 renameat2 并由目标文件系统支持原子无覆盖重命名。macOS、Windows 的发布分支尚待实机复测。

在本项目目录运行以下命令。目标必须为尚未存在的新目录，父目录需存在。

```sh
python export.py examples/cooling.ipynb lesson-out
python checks/check_package.py lesson-out examples/cooling.ipynb
python export.py examples/cooling.ipynb selected-out --cells 1,3-4 --prefer image/png,image/svg+xml
```

把整个 `lesson-out/` 交给排版人员。打开 `book.md` 阅读讲义，也可用 `pandoc lesson-out/book.md -o lesson-out/book.html` 生成同目录 HTML。示例包含四个单元，复用图片三次，写出两个独立 SVG。清单中 `repeated_keys.curve.svg` 指向单元 1、2，`unused_attachments` 另列单元 2 的草图。单元 4 用 HTML 的宽度属性把复习图设为 340 像素，并与单元 1 共用一个文件。

| 清单位置 | 如何核对 |
| --- | --- |
| `cells` | 单元序号从 1 起，保留输入的顺序、类型和可用的原始 ID |
| `references` | 每次图片引用都有一行，记录单元、原键或输出号、实际 MIME、原始字节数、完整 SHA-256 与相对路径。附件行的 syntax 区分 markdown 和 html-img |
| `repeated_keys` | 附件键在哪些选中的单元重复声明，可以用引用行比较实际摘要 |
| `unused_attachments` | 所选单元中未被支持的 Markdown 图片或 HTML img 引用的声明 |
| `warnings` | 含附件的 srcset、重复 src 属性、指向附件的普通链接、缺少可展示表示的代码输出等需人工处理的项目 |

`--cells` 支持单个位置和闭区间，按原顺序去重。默认导出全部单元。默认 MIME 顺序是 SVG、PNG、JPEG、GIF、WebP，`--prefer` 同时设置顺序和可用类型。消除歧义时，附件名先逐字匹配，再尝试 UTF-8 百分号解码。SVG 接受 XML 文本、文本片段数组和 base64；其他图片接受严格 base64（允许行间空白）。输出保留载荷字节。栅格图片检查文件签名，完整像素解码留给图像阅读器。

### 诊断与重试

| 退出码 | 发布结果 |
| --- | --- |
| 0 | 已交付。核查器将 Markdown 重开为 HTML，按单元和出现次序比对图片；提供原笔记本时，再逐项解码并与源字节比较 |
| 1 | 已交付诊断包。清单中的 `missing`、`unsupported-mime`、`invalid-payload` 或 warnings 可定位待修项；断开的 Markdown 图保留 URI |
| 2 | 参数、结构、读写或依赖出错。命令显示原因，已有的输入与目标目录保留 |

程序在目标同一文件系统的临时目录写完整包，再以一次无覆盖重命名发布。重试时选新的输出目录。未使用的附件只登记，单独出现时不改变退出码。

### 内容范围

按单元独立解析 CommonMark、管道表、删除线、任务列表和美元数学公式。语法树区分实际 `Image` 节点、普通链接、代码与原始 HTML。单元内的完整、折叠和快捷引用式图片都能解析。Markdown 会重排为等义写法，例如引用定义展开为行内链接。作者原始的缩进、列表符号或转义拼法可能改变。

代码与 raw 单元作为文字代码块保留。已存的流、异常、静态图片和纯文本输出可以移交，导出期间不会运行内核代码。HTML/Widget 等输出在有纯文本表示时回退到文本。Markdown 中的行内及块级 HTML 均可使用 `<img src="attachment:名称">`。程序仅替换 src 值，保留 alt、宽高、对齐、其他属性与容器。支持单双引号、无引号和多行属性。重复 src、附件 srcset 会给出诊断；CSS、data-src 和动态脚本生成的图片超出支持范围。外部 URI 和笔记本旁的文件由移交双方自行提供。SVG 和原始 HTML 保留源内容，适合处理可信讲义。读取器验证本工具消费的结构字段，完整 nbformat schema 校验可由 nbformat 完成。

## 复现

```sh
python checks/test_export.py
python checks/check_package.py demo/lesson examples/cooling.ipynb
```

可选的上游对照需网络首次取样并安装独立的 nbconvert 和 nbformat。样本固定到 commit 和 SHA-256，首次写入新路径。样本内图片的具体创作者未在回归文件内标明，因此仓库保存合成讲义与真实文件的测量记录，提供按摘要重建真实输入的方式。

```sh
python -m venv .oracle
.oracle/bin/python -m pip install nbconvert==7.17.2 nbformat==5.11.1
.oracle/bin/python checks/upstream.py attachment.ipynb --fetch
python export.py attachment.ipynb upstream-out
.oracle/bin/python checks/upstream.py attachment.ipynb --compare upstream-out
python checks/check_package.py upstream-out attachment.ipynb
.oracle/bin/python -B checks/html_upstream.py attachment.ipynb
```

[需求、参照与取舍](evidence/references.md) · [独立发现与作者修复](reviews/tool-v1.md) · [验收约定](evidence/plan.md) · [阶段记录](evidence/versions.md) · [独立评审入口](review/README.md) · [原创部分许可](LICENSE)

[当前版本独立复验、冻结源码与初审记录](reviews/DELIVERY.md)
