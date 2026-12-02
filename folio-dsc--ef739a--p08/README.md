# 印页边界 · Folio DSC

为档案与制印人员定位 PostScript 的物理页。输入一个 DSC 文件，输出每页在原文件的半开字节区间、原样标签、声明序号和带偏移的异常。示例有六行以 `%%Page:` 开头，只有三行属于外文档。这份 511 字节的套准图版中，第二页 proof 从字节 434 开始，第三页 final 从 459 开始。[示例输入](examples/marked.ps) · [实测报告](evidence/demo.txt)

## 运行

要求 Python 3.8 或更新版本，索引器只使用标准库。

```sh
python3 folio_dsc.py examples/marked.ps
python3 folio_dsc.py examples/marked.ps --json > index.json
python3 folio_dsc.py --json - < examples/plates.ps
python3 -B -m unittest -v
```

从项目目录执行下面的命令，提取第二页所在的原始字节供检查。生成可打印的单页文件还需处理文档的序言、资源及收尾程序。

```sh
python3 -c 'import json, pathlib; p=json.load(open("index.json"))["pages"][1]; b=pathlib.Path("examples/marked.ps").read_bytes(); print(b[p["start"]:p["end"]].splitlines()[0])'
```

## 解读清单

- `physical` 是从 1 开始的物理位置。`ordinal` 是作者写入页标的序号。`label` 是原样 DSC 标签，保留括号与反斜杠；JSON 用 Latin-1 一对一映射原始字节。逻辑标签可以重复或倒序。
- `start` 指向页标开头，`end` 指向下一顶层页标、Trailer、EOF 或物理文件末尾。每个区间含页面尾部清理代码。`blocks` 包含 BeginBinary/BeginData 的声明、载荷及结束标记边界。解析 LF、CRLF 和 CR。
- `declarations` 保存头尾记录及其位置。`(atend)` 从顶层 Trailer 读取。遇到无法相信的数据长度或嵌套结构，扫描停止，`complete` 为 false，当前页的未知末尾为 null。
- 退出 0 表示通过，1 表示可完成索引且有诊断，2 表示 I/O 或结构错误。结构错误仍可从标准输出取得部分报告，文件读取失败的原因写到标准错误。首次顶层 EOF 以后的附加内容会产生诊断。

范围为单份带 Adobe DSC 头的原始 PostScript 文件。程序按 Document、Resource、File、Font、ProcSet 作用域跳过嵌套页，按计数跳过已声明的数据。输入需适合装入内存。本版面向 DSC 3.0 常见页索引约定，未实现 PDF、DOS EPS 二进制封装、PJL、历史两参数 Pages 声明和完整 DSC 语法校验。需要渲染才能确定任意程序实际打印的页数。[研究与参照](RESEARCH.md)

## 版本证据

V0 先由 Ghostscript 10.05.1 写三页 PDF，pdfinfo 独立确认页数，再由 Poppler 25.03.0 生成 PS。增加嵌套、字节与行块后，逐行查找会得到六页。[探针与重建命令](evidence/probe.py) · [基准输出](evidence/v0.txt)

V1 用真实 CLI 测定原文偏移、嵌套及数据边界、三种换行、后置页数、截断、未闭合和零页输入。七项测试全部通过。[测试输出](evidence/v1-tests.txt) · [当前自写样例 JSON](evidence/demo.json)

历史 V0、V1、V2、V3 测试和独立评审所用的转换件分别为 12,796、13,001 字节，内含带 Glyph & Cog 声明的 xpdf 过程集。当前随附样例由项目手写。装有 gs、pdfinfo、pdftops 时，运行 `python3 -B evidence/probe.py` 可在临时目录重建两个历史转换件，随后独立核验页标、三页摘要和哈希。查看随附样例仅需 Python。[生成器源码与许可](RESEARCH.md#随附样例与外部生成器的归因) · [随附与外部样例对照](evidence/producer-recheck.txt) · [本次八项回归](evidence/distribution-tests.txt)

V2 复现了独立评审提交的嵌套文档反例。遇到没有配对开标记的 EndData 或 EndBinary 时，现在先检查块结构，再跳过内层页面信息。回归测试核对两种错误的准确字节偏移，复查原有嵌套合法数据块。[评审记录](../_lab/batches/20261202-ef739a/reviews/P08/p15.md) · [测试](evidence/v2-tests.txt)

### 复核任意一页的原始字节

运行 `python3 folio_dsc.py examples/marked.ps --fingerprint --json` 可为每个已闭合页得到 SHA-256。摘要覆盖从页标记开始、到下一页或文档尾标记之前的原始字节，包含原来的换行及嵌入数据。未正常闭合的页没有摘要。[示例结果](evidence/marked-fingerprints.json)

V3 为普通文件增加只读内存映射，以字节视图直接计算摘要，保留管道输入。用含 16 MiB 二进制块的独立样本测量 Python 峰值分配，并在写样本的同时用第二条路径计算预期摘要。测试程序核实两种读取方式的单页摘要完全相同。内存映射占用的内核页缓存不计入 Python 分配量，标准输入和超长单行仍可能消耗较多内存。[生成与测量脚本](evidence/large_block.py) · [实测](evidence/v3-allocation.txt) · [回归](evidence/v3-tests.txt)
