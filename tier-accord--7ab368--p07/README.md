# 双人语料合稿台 · Tier Accord

两人从同一 ELAN 转录分别工作后，档案编辑可以把可兼容的改动合在一起，并看到需要回听的文字、层与毫秒区间。三个输入文件与裁决均可离线流转。Python 3.9+，运行主程序只需标准库。

## 用一份河岸观察练习合稿

在本目录执行以下命令。输出使用新文件名和新目录。

```sh
python accord.py start examples/base.eaf examples/A.eaf examples/B.eaf -o river.case.json
python accord.py review river.case.json
python accord.py choose river.case.json ann/a1/value A -o river.reviewed.json
python accord.py export river.reviewed.json -o river-publication
python accord.py inspect river-publication/merged.eaf
```

第一段两人分别写为 “the river” 和 “River.”。查看三方读数后选 A 的正文，B 的结束点 950 ms 和译文“河流”都应保留。另外两段各有两个按顺序排列的词。分支 B 新建的注释、时槽与 A 的新 ID 重名，输出中的 B 注释使用后缀，父引用、同组前一词和时槽均指向相应 B 对象。演示 EAF 来自原创练习语料，媒体描述符是模拟档案位置，目录不含录音。

`review` 列出当前的分歧和三份源文档中的位置。先解决各字段和删除对修改，再逐个解决合并后出现的图约束问题。每次将报告中的完整 `id` 交给 `choose`，裁决可选 `base`、`A`、`B`。对于结构冲突，报告的 `values` 列出选择某版会复制的整组实体及空值。此选择可能覆盖组内先前采纳的字段。先检查受影响的键和邻近区间。可以重开较早的 case 并换选另一版。所有决定循环或失效时程序会中止。

`river-publication/` 中的 `merged.eaf` 可交给后续标注软件，`provenance.json` 提供各字段选择、结构覆盖、重命名对应、输入及结果 SHA-256。`case.json` 封存原始输入字节与裁决；用 `review` 再开，或在新目录重新 `export`。初始及中间 case 含完整语料，须按原始 EAF 的访问范围移交。失败退出码为 2；`review` 成功显示待裁决内容时返回 0。存在分歧时 `export` 会拒绝创建交付目录。

## 适用资料及验收

- 输入是同一祖本、同一媒资与相同层/类型定义的 UTF-8 EAF 2.8 或 3.0，每份至多 16 MiB。身份依据稳定的注释 ID 和时槽 ID；录音字节与祖本亲缘由提交人确认。
- 支持独立时间层、Included_In、带明确时标的 Time_Subdivision、Symbolic_Association、Symbolic_Subdivision。检验同层重叠、父层包含、连续切分、引用层型与单一线性前驱链。共享时槽作为一项实体合并。比较同一 ID 的正文、层、类型、起止槽和符号引用。
- 标签、层/媒资结构及其他模板数据取自祖本，并核对三份一致性（作者、日期和最后使用编号是例外）。带词表、词典、外链图、未定时槽或未知层型的文件请在 ELAN 核对后另行处理。无自动转码、ID 谱系推断或跨录音对齐。程序进行受支持层图的验证；未内置完整的 EAF XSD 校验。
- `examples/` 是可读 XML。已归档的 `evidence/publication/merged.eaf` 应有 4 层、8 条注释、6 个时槽，三个主层区间为 [0,950)、[1000,1700)、[2200,2800) ms。测试覆盖独立字段、同改去重、父删子改、分支新增同 ID 的各两条引用，以及独立改动合并后子音节越界。

## 参照与需求依据

| 参照 | 已展示的能力 | 本项目使用之处 |
|---|---|---|
| [ELAN 合并转录](https://www.mpi.nl/corpus/html/elan/ch01s02s12.html) | 两文件选择层、覆盖已有标注、只加入无重叠标注或重命名同名层 | 以共同祖本识别两个记录员对同一注释不同字段的编辑，用可重演裁决处理冲突 |
| [pympi Eaf API](https://dopefishh.github.io/pympi/Elan.html) | 提取时槽、对齐注释、引用注释及 previous 字段 | 用 1.71 独立读回交付件，核对区间、值、父节点及词序 |
| [eaf-rs](https://github.com/jenslar/eaf-rs) | 独立的 Rust EAF 读写实现 | 以能交给外部读写器的标准 EAF 为验收对象；本次未运行 Rust 实现 |

实际动机来自 ELAN 官方合并工作流；试验中的双人编辑内容为构造的田野练习。尚无真实记录员试用记录。格式边界参照 [MPI EAF 3.0 模式](https://www.mpi.nl/tools/elan/EAFv3.0.xsd)。

## 复验及材料

```sh
python evidence/v0_probe.py
PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests -v
# 可选：需要联网读取 MPI 模式和 PyPI wheel，环境中需有 lxml
python evidence/interoperability.py
```

[迭代与原始结果](ITERATIONS.md) · [完整演示交付](evidence/publication/) · [许可](LICENSE)。代码、示例 XML、中文例句与测试均为本项目原创，以 MIT 许可发布。没有分发第三方录音、模式文件或库源码。

## 接手后追溯一条记录

`python accord.py trace evidence/v3-publication/case.json slot/ts4_B` 从最终时槽找到三份源稿中的对应对象、直接引用和受影响的下游实体。时槽到主层注释是一条边，到子词是两条；`ann/a5_B` 能追到 B 稿原名 `ann/a5`。各事件按真实应用顺序列出，遇到结构裁决时，可看到它覆盖了哪些实体。`choose` 可用 `--note` 记录编辑取舍。

`python accord.py audit evidence/v3-publication` 从封存输入和裁决重新合稿、重开 EAF，再逐字节比对成品和核对来源文件。未经同步的 EAF 修改或裁决理由变动都会使验证失败。该操作检查包内一致性；需要验证发件人身份时仍须另有可信签名或校验值。

[选择 B 的交付 EAF](evidence/v3-publication/merged.eaf) 含 4 层、8 条注释、6 个时槽和 5 个重命名。MPI EAF 3.0 XSD 与独立 pympi-ling 1.71 均重开成功，实测三段主层时间、词所属的父注释和前驱正确。[核验命令结果](evidence/v3-audit.json) · [外部读回](evidence/v3-interop.txt) · [时槽追溯](evidence/v3-slot-trace.json) · [人工取舍](evidence/v3-decision-trace.json)

## 本次交付的复验依据

实际导出 4 层、8 条注释、6 个时槽的 EAF，用 MPI XSD 与 pympi 重开，独立追溯 14 个实体。 受验版本 `ff071a504c7b`。[workflow 复验](../_lab/batches/20261202-7ab3684e07cb/reviews/P07/workflow/V3.md) · [批次复现入口](../_lab/batches/20261202-7ab3684e07cb/README.md)
