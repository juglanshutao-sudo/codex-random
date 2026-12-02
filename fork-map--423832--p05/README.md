# Fork Map · AppleDouble 分叉清单

收到一个旧 Mac 文件夹或 ZIP 时，`._Coast.txt` 可能保存了正文之外的资源。Fork Map 把伴生文件配回正文或目录，检查描述符指向的字节是否完整，并为可独立识别的资源分叉计算 SHA-256。馆员可以从报告定位需要重新获取的文件，或将哈希附在接收清单中。原始文件全程只读。

## 三分钟查看一次接收任务

在本目录运行，使用 Python 3.10+ 标准库。首条命令使用真实的 libarchive 测试档案，第二条使用本项目编制的混合状况样本。

```sh
python -B forkmap.py scan examples/file-and-directory.zip --hash-data
python -B forkmap.py scan examples/folio-intake.zip --hash-data
python -B forkmap.py scan examples/folio-intake.zip --json > /tmp/folio-forks.json
python -B -m unittest discover -s tests -v
```

真实档案的两个伴生文件分别对应目录和普通文件。普通文件的资源分叉落在 [120, 134)，长度 14，SHA-256 以 `87f07e25` 开头。目录的资源条目长度为 0，哈希是空字节串的 SHA-256。空条目和完全没有资源条目的文件会产生不同的清单。[独立区间读数](evidence/v0.txt)

混合样本中，6 个伴生文件里有 3 个可以唯一配对，5 个项目需要复核。其中 Cliff 的资源条目与注释重叠，程序保留两个范围，暂缓给资源条目签发哈希。Tides 的描述符表被截断。Inlet 缺少对应正文，但其可独立读取的资源仍有哈希。两个 Harbor 伴生文件都指向同一个目标。Coast 是包含有效资源和 Finder 信息的完整对照。[终端实录](evidence/intake.txt) · [完整 JSON](evidence/intake.json)

## 输入与输出

`scan SOURCE` 接受目录或 ZIP，不解包文件。目录遍历保留层级；ZIP 使用中央目录及独立成员流。支持 `dir/._name → dir/name` 和 `__MACOSX/dir/._name → dir/name`。ZIP 中隐含的目录可以作为元数据的目标。精确匹配保留大小写和 Unicode 字符。只有大小写或正规化不同的候选会列在 `name_alternatives` 中，供人工核对。

|选项|用途|
|---|---|
|`--json`|输出有版本字段的 UTF-8 JSON。路径经过 JSON 转义，目录名在各记录内相对于输入根目录。|
|`--hash-data`|同时流式计算唯一配对到的普通数据文件的哈希，便于分别核对两种内容。|
|`--strict`|有待复核项时返回 1。普通扫描完成返回 0。参数错误或输入整体打不开返回 2。|
|`--max-sidecar-mib N`|限制单个伴生文件的处理大小，超限条目仍列入报告。默认 0，流式处理所有大小。|

`pairing` 为 paired、orphan、ambiguous 或 unavailable。它只描述命名关系，结构状态在 `issues` 和 `entries[].issues`。多个声明、同名 ZIP 成员、指向链接或特殊文件的关系都保留诊断。单个压缩成员的损坏允许其他可读条目继续核对。SHA-256 描述本次读取的字节；报告本身不认证档案出处。

## 范围与计算

解析器读取大端 26 字节头和每项 12 字节的描述符。它识别版本 1、2 的顶层结构，保留版本、平台字段和未知类型的整数 ID。ID 2 是资源分叉，ID 9 是 Finder 信息。端点使用左闭右开范围。程序检查表区入侵、文件尾外偏移、相交的正长度范围、重复 ID、非法的 ID 0，以及 AppleDouble 中出现的数据分叉条目。按起点排序即可识别相交组，即使范围嵌套。描述符表损坏时保留声明数量和实际可读描述符数量，停止解释载荷。

完整侧文件与有效资源共用一次数据读取。块大小 1 MiB，单个文件的内存随描述符数量增长，目录索引及 JSON 报告另随成员和条目数量增长。48 MiB 与 96 MiB 资源的实测值见阶段记录。[内存测量](evidence/memory.txt)

当前只识别上述两种点下划线命名。历史百分号命名、Netatalk 特殊目录、原生 HFS 分叉、AppleSingle 和 MIME 封装超出当前输入范围。程序不解析资源内的图标或文档结构，不将元数据写回正文。应扫描稳定的接收副本；这里没有文件系统快照机制。没有任何伴生文件的目录无法单凭这份清单证明曾经有分叉。

## 依据与样本来源

2026-12-01 核对了以下资料。图书馆记录提供实际馆藏背景。选择在解包前比较命名与字节区间，是本项目针对该场景的设计判断；项目没有开展馆员访谈。

- 美国国会图书馆记录了其手稿部等个人文献馆藏中的 AppleDouble，还有文件名及跨文件系统保存的背景。[格式描述 fdd000625](https://www.loc.gov/preservation/digital/formats/fdd/fdd000625.shtml)
- Apple 开发者笔记与 RFC 1740 附录定义整数端序、描述符范围、保留 ID 和两个文件的角色。实际样本的平台字段包含 Mac OS X，Finder 条目可含额外数据，因此清单保留原始范围。[Apple 开发者笔记](https://web.ics.purdue.edu/~tjohnson/appledouble_work/AppleSingle:AppleDouble.html) · [RFC 1740](https://www.rfc-editor.org/rfc/rfc1740)
- 英国国家档案馆 PRONOM 给出 v2 魔数和点下划线命名习惯。这里把文件名当作配对线索，仍检查文件头和描述符。[PRONOM fmt/503](https://pronom.nationalarchives.gov.uk/fmt/503)
- libarchive 用户报告了还原 Mac 元数据时的文件系统失败。这里实现只读的预检清单，用独立数据哈希、区间和返回码为人工处置保留依据。[libarchive issue 2396](https://github.com/libarchive/libarchive/issues/2396)

`examples/macosx-file3.zip` 和 `examples/file-and-directory.zip` 是 libarchive v3.7.7 的两件真实测试资产，从上游 uuencode 文本无损解码。二者分别验证剥离 __MACOSX 前缀、文件与目录配对。BSD 两条款版权与免责声明随样本提供。混合案例、构造脚本与核对脚本由本项目编制。[上游 ZIP 1](https://github.com/libarchive/libarchive/blob/v3.7.7/libarchive/test/test_read_format_zip_mac_metadata.zip.uu) · [上游 ZIP 2](https://github.com/libarchive/libarchive/blob/v3.7.7/libarchive/test/test_write_disk_appledouble_zip.zip.uu) · [版权通知](examples/NOTICE) · [混合案例生成器](examples/build_intake.py)

## 交付与迭代

项目负责人 `/root/p05`，批次 `20261201-423832b170`，登记提交 `93a4210`。本地验收在 Linux、CPython 3.12.14 上完成。

|阶段|实际改进与检验|
|---|---|
|V0|从两个上游档案独立读取三份伴生文件。其中两个空资源落在 EOF，另一份资源有 14 字节；验证目录也需要配对。[可重跑探针](evidence/probe.py)|
|V1|完成目录与 ZIP 扫描、区间诊断、双哈希、JSON 和严格退出码。9 个自动化测试通过。独立评审在受损的 DEFLATE 流上发现整份报告中断。|
|V2|按成员隔离解压失败。新增两条 CLI 场景分别损坏正文与伴生文件；两种情况下其他条目均可用，严格模式仍输出完整 JSON。10 个测试通过。|
|V3|哈希改为单次流式读取；增加 Unicode/大小写候选提示及横跨读块的内部资源测试。12 个测试通过。独立评审复测了早期损坏、命名冲突、真实目录和无效 ZIP。[测试实录](evidence/tests.txt) · [独立评审及复验](../_lab/batches/20261201-423832b170/reviews/P05-functional.md)|

`python -B evidence/memory.py` 可复现默认 48 MiB 的稀疏测试。测量对象是 tracemalloc 跟踪的 Python 分配，文件系统缓存与进程总 RSS 未参与比较。原始数据和实现版本哈希保存在测量输出中。
