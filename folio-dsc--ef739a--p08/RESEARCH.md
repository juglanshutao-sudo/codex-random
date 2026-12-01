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
