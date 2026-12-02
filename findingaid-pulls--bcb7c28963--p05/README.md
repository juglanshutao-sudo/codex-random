# Finding Aid Pulls · 档案实体盒调卷单

读者从检索工具中选中了三个文件夹，阅览室实际要调几盒，盒内又该核对哪些夹？这个离线命令行工具读取一份 EAD3 XML，从描述单元追溯到实体容器，将经核实的同盒请求合并成一行，保留每个所选单元、夹套路径与访问限制提示。适用于整理研究者预选清单的特藏馆员。

## 三分钟试用

在本目录使用 Python 3.9 或更新版本。所有运行依赖均来自标准库。

```sh
python3 pulls.py list examples/harbor.xml
python3 pulls.py list examples/harbor.xml --query proofs
python3 pulls.py pull examples/harbor.xml prints proofs exhibits
python3 pulls.py pull examples/harbor.xml prints --format json -o print-requests.json
./verify.sh
```

样本中两个系列都标作 box 007，实物标识分别是 HSA0007 和 HSA0088，结果应是两张盒单。第一盒覆盖三件，包含 folder 6 中的 sleeve A。单选 proofs 再选其父级 prints 时，同一来源只处理一次，JSON 的 selected_by 仍保存两次选择的理由。[实际调卷单](evidence/harbor-slip.txt) · [目录清单](evidence/inventory.tsv)

约克大学指南的真实位置可单独复核。运行 `python3 pulls.py pull examples/york-guide.xml air6`，应看到 F0266、1976-002、盒 007、夹 218 与文件题名。输入是按该馆公开指南中的位置手工重建的 EAD3 片段，保留盒号前导零。Harbor Print Cooperative 及异常集合均为本项目自建测试数据。[样本调卷单](evidence/york-slip.txt) · [约克大学操作说明](https://researchguides.library.yorku.ca/c.php?g=679513&p=4793228)

## 应用到自己的 finding aid

1. 从馆务系统导出带 EAD3 命名空间的 XML。用 list 搜索题名、unitid 或层级路径。第二列是 XML id；缺少 id 的单元可用第一列的位置键选择，如 @1.3。位置键只适用于该版本的文件。
2. 将一个或多个 XML id 或位置键传给 pull。默认包含所选分支下的容器记录，`--exact` 限于所选节点，`@0` 选择整份馆藏。每个未定位的叶级单元都会进入例外清单。
3. 阅读盒单和访问限制。JSON 保存每条完整容器声明、声明所属节点、使用的关联方法和选择来源。文本按盒及盒内位置汇总，保留每条描述路径。馆员按本馆的登记、阅览限制和库存状态提交调卷。
4. 输入有冲突时输出仍包含能够核实的其他单元，状态为 REVIEW NEEDED，退出码 2。查看例外后按实际的盒签或目录系统修正数据并重做。XML 或文件读写失败返回 1；成功返回 0。参数错误由 argparse 返回 2 并在标准错误给出用法。指定 -o 的单一输出使用同目录临时文件替换，解析错误时保留原有输出。

```sh
python3 pulls.py pull examples/needs-review.xml @0 --format json
```

该反例有三条待核记录，分别指向缺失父容器、声明多个父容器以及形成循环。关联不确定的整个描述单元均留待核对。另外一个已经核实的盒 Q-99 出现在输出。[实际例外输出](evidence/exceptions.json)

## 两套层级如何相遇

组件树由 archdesc、dsc 和 c / c01–c12 构造。容器均来自相应 did。工具先为整份文件建立 XML id 索引，然后从每个单元的最末容器逆向解析 parent，引入的上级容器可以出现在 XML 后面或其他单元。仅按单元树向上寻找最近盒号，可能把同属一个 series 的多个文件误配同盒。这里要求显式 IDREF，或在同一 did 内找到唯一的 box、carton、case、oversize box 来接纳未关联的 folder，后者会标记为 same-did。其他未关联容器类型视为独立顶层声明。

顶层 containerid 匹配且类型、标识文本一致时合并。单一 XML 声明可以被多个单元引用。两个独立、无实物编号的盒声明在同一系列中同名时，需要馆员判断。只有确认该系列的盒标唯一后才使用 `--trust-series-labels`；工具以最近 series 或 fonds（缺少该层时为集合）、容器种类和原始盒标组成键，并保留操作依据 series-label。不会跨不同实物编号合并。正式的 parent 支持 IDREFS，当前实物单据将多父情况送人工确认。

覆盖的错误包括 BROKEN_PARENT、DUPLICATE_ID、MULTIPLE_PARENTS、CYCLE、UNPLACED_FOLDER、AMBIGUOUS_LABEL、PHYSICAL_CONFLICT、NO_CONTAINER、EMPTY_CONTAINER 与无效选择器。单元的访问说明取自身与祖先 accessrestrict 的文本。工具面向本地工作人员，生成的单据须按机构自己的流程复核；它不查询实时馆藏、不提交预约、不解释阅览许可。一次处理一个自包含 EAD3 导出，采用内存索引，读取本工作流所需字段，不执行 XSD 全文校验或加载 DTD。

## 依据与参照

- **EAD3 Tag Library** 的 container 章节说明了标号、容器标识与 IDREFS 的区别，并同时给出显式 parent 和同一 did 并列 box/folder 的实例。采用两者时分别保留关联依据。实读标签文档。[美国国会图书馆 EAD3](https://www.loc.gov/ead/EAD3taglib/tl_ead3.pdf#page=169)
- **ArchivesSpace** 的 Top Container 接口可按馆、标号或条码检索并返回对象引用。借鉴把实物标识独立于描述树和显示盒号的做法。实读官方接口与示例请求，本项目离线运行。[ArchivesSpace API](https://archivesspace.github.io/archivesspace/api/#find-top-containers-by-their-indicators-or-barcodes)
- **Archives at Yale** 的申请流程明确允许同盒多个文件夹只提交一次，而实际开放条件由馆方判断。以一盒一行和馆员核对状态对应这个操作。实读馆方操作指南。[Yale Library](https://ask.library.yale.edu/archivesatyale/faq/233066)
- **York University** 的调卷示例同时需要 accession、盒号、fonds 名称和文件信息。用其公开例子对照输出的完整路径与原始标号。实读馆方指南。[York University](https://researchguides.library.yorku.ca/c.php?g=679513&p=4793228)
- **SAA 技术分委会示例**含多次重复的无条码盒声明。以严格和馆员确认两种策略核对实际 XML 中的 12 个文件级单元。该文件是分委会公开的虚构馆藏示例。[SAA 原始示例](https://github.com/SAA-SDT/TS-EAS-subteam-notes/blob/master/functions-subteam/WhitePaper_examples/Example%20EAD3.xml)

## 交付与验收

P05 负责人维护本目录。核心模块为 [findingaid.py](findingaid.py)，操作入口为 [pulls.py](pulls.py)。离线 [验收脚本](verify.sh) 核对来源追溯、跨单位父引用、不同实体同盒号、访问说明、重复 XML id、异常报告和原件保护。V0 的技术风险是两种层级混淆，V1 的目标是从选取单元到可核对单据的完整流程。[V0 原始结果](evidence/v0.txt) · [V1 实测记录](evidence/v1-verification.txt)

外部样本复验时下载上列 SAA 原 XML，运行 `python3 -B evidence/check_saa.py "/path/to/Example EAD3.xml"`。脚本先核对原 XML 的 SHA-256，再检查严格策略产生的 12 条待核记录与经确认策略的三盒（分别关联 4、5、3 个来源）。[实际运行记录](evidence/saa-verification.txt)

## 按档号及实物标识查来源

同一文件夹可同时属于一个 fonds、一个 accession 和一个文件号。V2 在每条 JSON 位置的 `source_path` 中按层级列出 XML 位置、组件 id、题名、level、otherlevel 和全部 unitid。每个 unitid 保留值及其类型、label、identifier、国家和机构代码（原文存在时）。查看文本单中的 References 可区分上级 accession 与文件号。容器的顶层声明在其他单元时，单据额外给出其声明来源。按系列归并无条码盒时，明确标为 accession 的单元号也参与区分。下面的回归样本按约克指南的公开位置重新分层，附加的 PP 为模拟系列号。[分层示例](examples/accession-levels.xml) · [实际单据](evidence/v2-accession-slip.txt)

```sh
python3 pulls.py list examples/accession-levels.xml --query 1976-002
python3 pulls.py list examples/harbor.xml --physical-id HSA0007
python3 pulls.py list examples/harbor.xml --physical-id HSA0007 --query I/2
```

按外层 containerid 精确查询会解析跨单元父引用，并返回关联单元的层级、档号与来源 TSV。HSA0007 对应三条来源，其中 letters 的盒声明来自 posters。追加 I/2 将结果限于 Printer correspondence。查不到时表格只有表头。查询范围内存在待核定位时，已核实的来源仍在标准输出，待核项目在标准错误，退出码为 2。[样本查询结果](evidence/v3-barcode.tsv)

## 复核保存的申请单

```sh
python3 pulls.py pull examples/accession-levels.xml air6 --format json -o request.json
python3 pulls.py recheck examples/accession-levels.xml request.json
python3 pulls.py recheck examples/needs-review.xml evidence/exceptions.json
```

新导出的 JSON 保存 XML 原始字节的 SHA-256、组件选择范围和馆员确认的归并策略。recheck 重新执行所存策略，在终端给出逐字段差异，文件保持原样。复核退出码如下。

| 退出码 | 含义 |
|---|---|
| 0 | 所存申请单与该 XML 一致，可以交馆员核对 |
| 1 | 无法读取清单、XML 或策略，或所存清单来自不带凭据的旧版本 |
| 2 | 所存清单与 XML 一致，清单仍有未确定的调卷位置 |
| 3 | 原 XML 字节或重算结果出现差异，需核对来源版本、档号和变动位置 |

XML 空白、编码和换行变动也会改变字节摘要。复核证明当前文件可重现这份单据；身份认证、审批和实时可用性由机构系统提供。[可复核样例](evidence/accession-receipt.json) · [原件与变更样本的实测](evidence/v3-replay.txt) · [阶段记录及已知边界](evidence/stages.md)

## 独立评审与交付记录

[独立评审与修复复验](docs/reviews/README.md) · [运行版本及证据摘要](project.json) · [同批作品与验收](../_lab/batches/20261202-bcb7c28963/report.md)
