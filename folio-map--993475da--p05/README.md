# 页标簿 · Folio Map

把读者看到的印刷页码与 PDF 的物理页序对应起来。适用于扫描图书的整理、索引校对和档案交接。例如这本原创潮汐记录册的第 11 张纸印着 `App-BB`，第 4 和第 12 张都印着 `1`。查询返回所有对应页，修改后的 PDF 可直接交给读者。[原扫描样本](examples/north-inlet.pdf) · [已标注样本](examples/north-inlet-labelled.pdf) · [可编辑映射](examples/tide-map.json)

## 从书页到可导航的 PDF

需要 Python 3.10 或以上和 pypdf。下面命令在项目目录执行。新建的输出文件名必须可用。

```sh
python3 -m pip install -r requirements.txt
python3 folio.py extract examples/north-inlet.pdf -o current.json
python3 folio.py apply examples/north-inlet.pdf examples/tide-map.json -o corrected.pdf
python3 folio.py lookup corrected.pdf --label 1
python3 folio.py lookup corrected.pdf --page 11
python3 folio.py extract corrected.pdf -o reopened.json
python3 folio.py lookup reopened.json --label Plate
python3 folio.py lookup reopened.json --label 01
```

原稿只有物理顺序 1–12。在自己的任务中，先导出映射，打开原稿核对实印页码，再用文本编辑器为每个重新编号处添加一行范围。示例的 `tide-map.json` 是这一步的成果。查询 `1` 返回两个闭区间 `[[4,4],[12,12]]`，查询 `Plate` 返回 `[[7,8]]`。查询带前导零的 `01` 返回零项，因为这里的十进制栏生成 `1`。相邻命中合为一个闭区间，跨栏重号仍列出所有位置。程序依次反解每个编号区间，常量区间一次返回整段；查询时间随规则数量和查询文字长度变化。PDF 首次打开还要读取页面树。格式或写入错误使用退出码 2，并在标准错误中提供原因。写入成功使用退出码 0。

## 映射约定

`format` 固定为 `folio-map/1`，`pages` 是纸张总数，`ranges` 依物理页严格递增排列，从 1 开始。每个范围延伸至下个起点之前，最后一个延伸到书末。只需在页标逻辑发生变化的页上加一条规则。

| 字段 | 含义 |
| --- | --- |
| `page` | 本范围起始物理页，从 1 计数 |
| `style` | `decimal`、`roman-upper`、`roman-lower`、`alpha-upper`、`alpha-lower` 或 `literal` |
| `prefix` | 可选的 Unicode 前缀，默认空字符串。`literal` 原样重复该值 |
| `start` | 范围的首个编号，默认 1。PDF 字母序为 A…Z、AA、BB…ZZ、AAA… |

例如 `{"page":9,"style":"alpha-upper","prefix":"App-","start":26}` 对应第 9 张为 App-Z、第 10 张为 App-AA。文字前缀保留大小写和空白，查询精确匹配。单个标签最多 4096 个字符。ZIP 解包、OCR、改变图像中的印刷数字、页面重排均在流程外；页序和页数由使用者核对。相同页数的不同版本可以复用映射，此时应先核对各编号重启点。

工具在根目录的 `/PageLabels` 读取 PDF number tree，支持 `/Kids`、`/Nums`、间接对象、可选边界和隐式十进制编号。写入时追加增量修订，只更新目录对象。简单输入使用传统交叉引用表；复杂历史使用编号从上一修订 `/Size` 开始、包含自身偏移的交叉引用流。需要该格式的旧 PDF 在目录声明 PDF 1.5。保留已有永久文件标识符、更新修订标识符。发布前重新打开新文件，逐块比对整个原文件前缀、页对象引用及页标规则；文件系统须支持同目录硬链接，以便独占发布。原文件保留所有历史字节，故不适合清除敏感历史内容。加密文件请先取得获授权的解密工作副本，签名或认证文件使用未签名的工作副本。

## 复验

```sh
python3 -m unittest discover -s tests -v
python3 evidence/check_readers.py
python3 evidence/reverse_bench.py
```

测试覆盖导出、重开、三次连续修订、罗马数字区间内部最大长度、反查对照、输入错误与输出保护。第二条需要 Linux 的 Poppler GLib、GObject/GLib 和 `pdftoppm`；它用另一套 PDF 引擎核对所有页标，并比对 12 对以 72 dpi 渲染的页面像素。基准命令对相同的 4 次查询比较逐页扫描与区间反解，逐项核对结果。PDF 已随附，演示无需额外制图软件。可选的 `examples/make_scan.py` 以 Pillow 和 ReportLab 生成书页、书签和内部链接。样本、文字、图线和测量数据为本项目原创的演示材料，适用项目的 MIT 许可证。

## 依据与取舍

- 英国 Society of Indexers 2016 年的工作说明记录了前置页导致屏幕页码与书页不一致，也介绍了拆分文件和事后调整索引号码的做法。本工具的可观察目标是保留完整书册，使编辑和读者可以按原页标定位。[原文第 10 张](https://www.indexers.org.uk/wp-content/uploads/2017/03/SIdeligths-2016-2-April.pdf#page=10)
- W3C 的 PDF17 给出了罗马数字前置页、主文和带字母前缀附录的示例。这里用三种序列、重复图版及重启的补编验证。页标是可访问性检查的一项，本项目未认证文档的整体可访问性。[W3C WAI PDF17](https://www.w3.org/WAI/WCAG22/Techniques/pdf/PDF17)
- qpdf 已有命令行页标规则；本工具增加可携带的 JSON 往返、用户输入校验和重复页标的全部匹配。qpdf 的文档编辑能力及文件类型覆盖更广。[qpdf 页标选项](https://qpdf.readthedocs.io/en/stable/cli.html#option-set-page-labels)
- pypdf 的范围接口和规范化 PDF 字母编号是语义参照，其读取器与对象序列化是实现依赖。本项目自行解析嵌套 number tree，并记录实际读者实现之间的差异。[pypdf PdfWriter](https://pypdf.readthedocs.io/en/6.21.0/modules/PdfWriter.html)

资料查阅日期为 2026-12-01 UTC。上述需求来自公开工作说明，未进行用户访谈。项目负责人为批次 20261201-993475da 的 P05。核心不确定性为编号跨 Z 后的约定与保存后的真实文档兼容性。审查版本、实测差异和验收记录见 [研发记录](evidence/stages.md)和[独立评审](reviews/acceptance.md)。

## 独立终验与交付

本批验收所用代码为 `91aa082bd`。各项复核均保留原始发现及修正后的结论。[独立评审](reviews/README.md) · [批次报告](../_lab/batches/20261201-993475da/report.md)
