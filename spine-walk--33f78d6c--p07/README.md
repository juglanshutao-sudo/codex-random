# Spine Walk · EPUB 目录验收

编辑删改章节或重新生成电子书后，读者仍可能看见书目，却跳不到所选小节。Spine Walk 打开本地 EPUB 3，逐条列出目录文字、原始链接、落点在阅读顺序中的位置，以及编辑应查阅的文件。默认只读，全程可离线运行。负责人为 P07 项目作者，目录为 `spine-walk--33f78d6c--p07`。

## 试用

在本目录运行。开发和验证环境为 Linux、CPython 3.12.14，仅依赖标准库。

```sh
python spine_walk.py examples/childrens-literature.epub
python spine_walk.py examples/childrens-literature.epub --entry 5
python spine_walk.py examples/childrens-literature.epub --json > report.json
```

随附的公开样书把封面、目录、正文依次放在 spine 的 1、2、3 位。22 个目录链接都进入第 3 位的同一份正文，分别命中 22 个锚点。封面和目录显示“目录命中 0”可供人工核对，不会产生错误。[实际终端输出](evidence/v1-real.txt)

用一个空目录中的新文件名演练编辑和复验。以下第一轮审计预期返回 1。

```sh
python examples/editor_roundtrip.py examples/childrens-literature.epub broken.epub
python spine_walk.py broken.epub --entry 2
python spine_walk.py broken.epub --json > broken.json
python examples/editor_roundtrip.py broken.epub repaired.epub --repair
python spine_walk.py repaired.epub
```

打开有问题的报告，在 `renditions[0].issues` 找到 `MISSING_ID`。该条记录给出目录文件 `EPUB/nav.xhtml`、第 2 个入口 `BIBLIOGRAPHY` 和目标正文 `EPUB/s04.xhtml`。在电子书编辑器中搜索 `#old-bibliography`，将其改回 `#pgepubid00495`。示例修复脚本执行同一项改动，写入新的文件。复验的可达数从 21/22 回到 22/22。[故障样本的完整 JSON](evidence/v1-broken.json)

## 在嵌套目录里定位入口

`--entry 5` 在真实样书中展开到作者分组 Abram S. Isaacs、篇名 190 A FOUR-LEAVED CLOVER 和小节 I. The Rabbi and the Diadem。报告给出目录文件中的层级 `toc > ol/li[1] > ol/li[3] > ol/li[1] > ol/li[1] > a`，再列出目标 `EPUB/s04.xhtml#pgepubid99001`。每一级编号从 1 开始。全书目录序号方便选条目，层级位置可区分同名条目。[第 5 条定位结果](evidence/v3-grouped-entry.txt)

在故障副本上运行 `--entry 2`，可以直接用源条目标记 `np-315` 找到需要修改的链接。修复后对新文件使用相同编号，目标片段和可达状态随之更新。[修复前](evidence/v3-locate-broken.txt) · [修复后](evidence/v3-locate-fixed.txt)

## 阅读报告

- `renditions` 遍历容器声明的每一种呈现，记录 OPF 与导航路径。每个 spine 项给出原声明的 `idref`、顺序、`linear` 和实际命中数。
- `toc` 依次给出原始 `href`、解码后的 ZIP 路径及片段、spine 位置、目录文字、验证状态。文本报告用从 1 开始的目录编号定位条目，JSON 同时保留原始和解析后路径。`breadcrumb` 包含上层章节及 span 分组名，`list_path` 为各层同级序号；若列表项声明了 id，`source_id` 给出该值。目录诊断用 `toc_index` 关联到条目。
- 错误包括找不到文件、清单资源缺失、无效 idref、目录目标不在 spine、缺少或重复的片段 id、错误的命名空间。相邻成功落点逆序时给出 `TOC_BACKTRACK` 编排提示。
- 退出码 0 表示受支持的检查完成，允许编排提示。1 表示存在错误（含输入无法打开）。2 表示命令行参数错误。3 表示没有已知错误但存在需要另行验证的目标。`summary` 分别记录错误、提示、待验证数。

## 机制、承诺与范围

从 `META-INF/container.xml` 找 OPF，将 manifest 的 `id` 与 spine 的 `idref` 关联，再从标有 `nav` 的资源里定位 `epub:type="toc"`。清单链接相对包文档，导航链接相对导航文档，仅将 TOC 主 ol 的 li 及其嵌套列表中的直接子链接计为入口。按文档顺序合并文字、图片 alt 与内联元素后的文字。支持 XHTML 的本地 `head/base`、片段独占链接和 UTF-8 百分号编码。对 XHTML、SVG 正文按 XML 文档顺序建立 id 索引，验证落点和逆序，并复用同一文档的索引。接受 `id` 和 `xml:id`。

产品目标是让编辑能在重打包后独立验收“目录中的这个名字究竟通往哪一章”。验收涵盖公开样书、故障定位、修复后重新打开、目录顺序提示，以及错误输入的机器报告。核心难点在于同一文件中的多个锚点、包与目录处于不同目录、非线性 spine 和同一锚点被重复定义。不同阅读器对高级片段的解释仍有不确定性。

范围为 EPUB 3 的静态书内目录。CFI、SVG 视图表达式、查询参数、导航中的 xml:base、外部阅读器回退均可能需要人工验证。CLI 不执行脚本或解密 DRM。仅对声明的 TOC 链接进行可达性审计，图片、样式、元数据及整书合规性请使用 EPUBCheck。单 XML 文件 16 MiB、累计 XML 读取 96 MiB、目录深度 128 层，超限列入待验证。资源顺序提示依据 XML 元素顺序，读者实际看到的版面会受 CSS 和设备影响。

## 需求与参照

《Category Theory Illustrated》的实际投稿问题包含 `EPUB/nav.xhtml` 第 13 行第 18994 列的未定义片段。DAISY 的可访问性测试书也曾在导航文件里出现同类错误。两例说明有效的诊断需要同时指出链接来自哪个目录条目、目标文档与锚点。[投稿记录](https://github.com/abuseofnotation/category-theory-illustrated/issues/62) · [DAISY 测试书记录](https://github.com/daisy/epub-accessibility-tests/issues/121)

| 已查阅参照 | 对本项目的影响 | 可采用的互补能力 |
|---|---|---|
| W3C EPUB 3.3，§4.2、5.7、7.3–7.4 | rootfile 相对容器根，spine 定义默认阅读顺序，toc 必须指向顶层正文，推荐同时保持书内和文档内次序 | 本工具给出顺序提示。完整内容模型与规范验证交给其他验证器。[规范](https://www.w3.org/TR/epub-33/) |
| EPUBCheck 消息目录 RSC-011、RSC-012 | 分别检查“目标未列入 spine”和“片段未定义”，再附条目名、目标与命中统计 | EPUBCheck 覆盖全书合规并能报告源行列。本工具的定位以条目顺序和文字为单位。[消息目录](https://www.w3.org/publishing/epubcheck/docs/messages/) |
| calibre 编辑器的 Edit Table of Contents、Check book、Table of Contents view | 编辑可以按目录入口打开章节并修复，将“定位、修复、重开验证”作为示例流程 | calibre 提供可视编辑和落点预览。Spine Walk 供应可保存、可批处理的离线报告。[编辑手册](https://manual.calibre-ebook.com/edit.html#editing-the-table-of-contents) |

本目录由作者使用 Python、zipfile、ElementTree、unittest 和命令行实现。独立评审在 V1 实测发现标题中的链接被误计以及图像目录条目失去名称。V2 修正后，作者用评审生成的四份 EPUB 做回归。V3 增加按条目定位来源与目标的命令。独立复验结论以批次审查记录为准。

## 复现与来源

```sh
python evidence/probe.py
python -m unittest discover -s tests -v
sha256sum -c evidence/v3.sha256
```

[阶段记录](evidence/STAGES.md) · [测试原始输出](evidence/v3-tests.txt) · [样本下载、归属与许可](examples/SOURCE.md) · [工具代码许可](LICENSE)
