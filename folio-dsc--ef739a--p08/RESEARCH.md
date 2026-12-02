# 使用场景与设计依据

数字档案室保存由排版或制印程序导出的 PostScript。操作员需要定位“第三个印刷页从哪个字节开始”、预检机读页数、识别插图中的页标。将含 EPS 插图的文件逐行搜索 `%%Page:` 会把内嵌页也算进去。Ghostscript 明确把 DSC 结构列为抽页与 N 合 1 的基础。这是以公开文档和可复现样本支撑的使用场景，尚无操作员访谈或生产归档的准确率数据。

| 参照 | 实际应用与差异 |
| --- | --- |
| [Adobe DSC 3.0 技术说明 5001，第 4、5 节](https://web.mit.edu/PostScript/Adobe/Documents/5001.DSC_Spec.pdf) | 页标签和物理序号是两个字段。页区间以顶层页标起始，尾段可兑现头部的延后声明。字节计数含原始换行与十六进制文本的空格，据此用字节游标处理数据块。 |
| [Poppler pdftops 手册源码](https://cgit.freedesktop.org/poppler/poppler/tree/utils/pdftops.1) | 用独立转换器生成可复核的 PostScript。V0 将手绘三页图形交给 Ghostscript 转 PDF，再交给 pdftops 导出。页数基准来自 PDF，索引服务于转换后的原始 PS。 |
| [Ghostscript 10.05.1 高级设备文档，ProduceDSC](https://ghostscript.readthedocs.io/en/gs10.05.1/VectorDevices.html) | 文档说明 DSC 注释与页面抽取及拼版的关系。工具仅输出偏移；后续重新生成独立文件仍需带上资源、序言与收尾。 |
| [美国国会图书馆 EPS 格式说明](https://www.loc.gov/preservation/digital/formats/fdd/fdd000246.shtml) | 被嵌入 EPS 可自带页信息，外部 PS 与内部资源须各自计数。由此在变体样本加入嵌套页、内层 Trailer 与 EOF。 |

## 核心风险与验收

1. 三页 PDF 派生的 PS 必须得到恰好三段，起点与 Poppler 页标逐字节相符。
2. 变体加入三个会欺骗逐行检索的页标。外文档仍须三页；半开区间以原始文件为基准，每个已确认页尾均能核对。
3. 计数越界、嵌套不配对必须令报告标为部分索引。区间未知时保留 null。缺额、错误序号、延后声明未兑现要提供原文位置。
4. 本实验仅覆盖已列生成器与构造变体。随意 PostScript 程序能动态产生任意输出页；偏移索引描述 DSC 结构。内存随输入文件长度增长。

[V0 实测](evidence/v0.txt) · [V1 子进程测试](evidence/v1-tests.txt)

## 随附样例与外部生成器的归因

随附的 [plates.ps](examples/plates.ps) 是本项目手写的三张套准圆图版。[marked.ps](examples/marked.ps) 取同一原稿，加入项目编写的嵌套文档和计数块，并把页数声明移至文档尾。两份交付样例完整可读，逐页执行 Ghostscript 后的三幅图均相同。真实转换另由本机外部工具运行。探针将结果写进临时目录，并单独报告其来源、页数、原始偏移和哈希。[生成与核验程序](evidence/probe.py) · [本次实测](evidence/producer-recheck.txt)

**历史 V0 至 V3 中的两份转换件。** Ghostscript 10.05.1 从同一套准图版生成 PDF，Poppler pdftops 25.03.0 将 PDF 转为 PS。Debian 本机的 poppler-utils 与 libpoppler147 版本均为 `25.03.0-5+deb13u4`。输出头把生成器列为 Poppler，嵌入的资源名为 `procset xpdf 3.00 0`，原声明为 `Copyright 1996-2011, 2022 Glyph & Cog, LLC`。第二份历史转换件复制了同一资源；新增的三个诱导页标来自本项目。两份转换件内资源区间（含开闭标记及换行）共 10,829 字节，SHA-256 均为 `c9fdb813422fbd4aeac319c3f65493ad12f143e39bb3fbda646fe0bccf46ba56`。[外部转换历史基准](evidence/v0.txt)

**源码和许可。** 已核对上游 25.03.0 发布包：`poppler/PSOutputDev.cc` 的 `prolog[]` 保存 PostScript 过程定义，`PSOutputDev::writeXpdfProcset()` 根据输出级别写入程序和版权声明。发布包内 `README-XPDF` 的 License & Distribution 段允许选择 GPL v2 或 GPL v3。该 C++ 文件另注明 Poppler 项目对此文件的改动适用 GPL v2 或之后版本。本机两包的 Debian 版权文件列核心许可为 GPL-2 或 GPL-3，二者文件的 SHA-256 均为 `484de4197d7d27f12f5b18df19e557808fa0bbbd060004bd56385c5f7cbfd880`。已核对的上游压缩包 SHA-256 为 `97da4ff88517a6bbd729529f195f85c8d7a0c3bb4a3d57cb0c685cbb052fe837`。[Poppler 25.03.0 完整源码发布包](https://poppler.freedesktop.org/poppler-25.03.0.tar.xz) · [实际写入函数](https://gitlab.freedesktop.org/poppler/poppler/-/blob/poppler-25.03.0/poppler/PSOutputDev.cc) · [上游 Xpdf 许可说明](https://gitlab.freedesktop.org/poppler/poppler/-/blob/poppler-25.03.0/README-XPDF) · [GPL v2 全文](https://www.gnu.org/licenses/old-licenses/gpl-2.0.html) · [GPL v3 全文](https://www.gnu.org/licenses/gpl-3.0.html)

本机可用 `dpkg-query -W poppler-utils libpoppler147` 核对工具版本，查看 `/usr/share/doc/poppler-utils/copyright` 及 `/usr/share/doc/libpoppler147/copyright` 核对包级声明。运行 `python3 -B evidence/probe.py --keep-generated /tmp/new-folio-examples` 可将外部生成物保留在一个新目录。该目录内的 `poppler.ps` 和 `marked.ps` 分别对应旧报告的 12,796 和 13,001 字节；发行目录中的 `examples/marked.ps` 是当前 511 字节的自写样例。结构索引程序独立读取这两类字节流。
