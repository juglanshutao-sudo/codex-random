# Folio Splits · 树拓扑核对

两份目录、抄本关系假说或聚类结果使用同一批叶标签时，哪些分组一致？哪些只是有人分得更细？哪些观点无法同时成立？Folio Splits 读取两棵 Newick 树，计算无根、无权 Robinson–Foulds（RF）距离，并为实质冲突指出四个可以回查的叶。重排括号内的顺序或改写根的位置都不会引起假冲突。

## 运行一次比对

需要 Python 3.10 或以上，仅使用标准库。在本目录执行以下命令。输入是每个文件一棵 UTF-8 Newick 树，任意一个文件位置可以写 `-` 从标准输入读取。

```bash
python3 -B folio.py compare examples/left.nwk examples/right.nwk
python3 -B folio.py compare examples/left.nwk examples/right.nwk --format json -o comparison.json
python3 -B folio.py verify comparison.json examples/left.nwk examples/right.nwk
```

演示中的五个抄本代号是虚构数据。两位整理者都把 `MS,1` 与 `O'Brien` 放在一起。左树把 C、D 配成一组，右树把 C、E 配成一组。首次命令输出 RF 2、共有 1、两侧各独有 1、冲突分裂对 1。只保留 C、D、E 与 `MS,1`，即可在两棵树上分别观察到 `CD | E MS,1` 与 `CE | D MS,1`。验证命令给出 `OK  RF=2  certificates=1`。证书在 JSON 中使用数组，可以可靠表示代号里的逗号、空格或引号。

```bash
python3 -B folio.py compare examples/index.nwk examples/left.nwk
python3 -B folio.py compare examples/duplicate.nwk examples/left.nwk
python3 -B acceptance.py
```

第一条仍然得到 RF 2，但输出“右树严格细化左树”、冲突数 0。目录将五个叶并列，左文件没有表态的分组可以全部补上。第二条是故意保留的反例，报告重复的 C 和文件内行列，退出 2。比较成功时退出 0，发现分组冲突也算成功完成比较。读入、输出或验证失败时退出 2；解析失败不会覆盖已有输出报告。

## 读报告

| JSON 字段 | 核对内容 |
| --- | --- |
| `labels`、`splits` | 叶按 Unicode 码点排序。每条分裂记录较小的一侧，另一侧取全部叶的补集。两侧大小相同时记录包含最小标签的一侧。S 编号在这对输入内引用同一分裂。 |
| `present`、`incompatible_partners` | `both` 为共有。`left` 或 `right` 且冲突对手为 0，表示对侧留有细化空间；正数表示与多少条对侧分裂相冲突。一棵树内可以同时有这两种独有分裂。 |
| `relation` | `identical` 为相同，`left_refines_right` 与 `right_refines_left` 指定严格细化方向，`compatible_with_common_refinement` 为双方各有可合并的细节，`incompatible` 表示至少一对分裂无法共存。 |
| `counts`、`rf` | RF 等于两侧独有分裂数之和。冲突对数逐对计数，同一分裂或同一组四个叶可能出现在多个冲突对中。 |
| `certificates` | 按分裂位集顺序返回冲突对；每对各给一个四叶证书。默认最多 12 个，使用 `--witness-limit N` 修改。即使设为 0，计数也会遍历全部冲突对。 |
| `left`、`right`、`same_root_partition` | 记录根的直接孩子数、单孩子节点、带引号的叶、内部标签、枝长和注释的数量。根分区比较忽略外层单孩子包裹，按根的各个孩子所覆盖的叶集比较。在两树拓扑相同的前提下，此值为假可定位书写根发生的移动。 |
| `split_scope` | 差异报告的此字段为 `differences`。完整报告沿用 V1 格式。 |
| `input_sha256` | 左右源文件原始字节的 SHA-256，绑定顺序、换行和注释。重新排版源文件后应重新导出。此字段用于复验输入一致性。 |

## 方法与风险实验

1. **消除书写根的影响。** 后序遍历将每条边下方的叶编码为位集。用“较小一侧、平分选最小叶”把边与反向边规范为同一键。丢弃单叶分裂和整树，按键去重。二度根插在边中间或多个单孩子节点伸长一条边时，只产生一个非平凡分裂。解析器使用显式栈；验收覆盖深度超过 1,000 的梳状树。
2. **把缺少信息与矛盾分开。** 对每对独有分裂 A|B 和 C|D，检查 AC、AD、BC、BD 四个交集。至少一个为空即可同时出现在某棵树上；四格全有叶时，从每格取标签最小的一叶，得到两种互斥配对。所有分裂两两兼容时，存在共同细化。这一步还能处理双方都有独有细节的情形。[分裂等价定理与四交集判据](https://link.springer.com/article/10.1007/s11538-021-00911-6)
3. **从源文件复核四叶。** `verify` 重新解析两份源文件，核对原始字节摘要并重算整个报告。对报告中的每组四叶，再把树视作无向图，用单位边长广度优先搜索计算六个叶间距离。在三个“两对距离和”中，唯一较小的一对给出原树实际显示的配对。该复核路径不调用分裂交集生成证书；解析器与比较命令共用。

V0 先用五叶位集验证补集同一性、互斥证书、RF 与冲突的区别。实验和原始输出分别在 [v0.py](evidence/v0.py) 和 [v0.txt](evidence/v0.txt)。V1 接入文件、位置诊断、五种关系、完整分裂清单和报告复验。[验收套件](acceptance.py) 包含外部手列的[六对树](examples/hand-cases.json)，另以五叶树的组合结构生成全部 26 种无根拓扑（1 棵星形、10 棵单分裂、15 棵双分裂），对全部 676 个有序对验 RF、对手数与证书。另测六叶平分、局部兼容与冲突共存、分支注释、长链、证书上限、调换输入和篡改。实际导出的[报告](evidence/comparison.json)与[验收记录](evidence/acceptance.txt)可离线复查。

## 来源、需求与边界

2026-12-02 使用网页读取器打开下列原文及官方说明。这里的实际需求依据是已有工具和论文所描述的比较步骤，未进行用户访谈。把四叶证书用于馆藏分组的人工复核是本项目的应用假设。

- PHYLIP 的 Newick 说明列举了同一树的多种排列以及在其他边上定根的等价写法。用其确定根与文本顺序的处理方式。此工具同时要求非空且唯一的叶名。[The Newick tree format](https://phylipweb.github.io/phylip/newicktree.html)
- scikit-bio 的 RF 文档说明了无根模式的二分对称差；Newick I/O 示例展示了注释、内部名、枝长和转义单引号。这里固定采用无根计数，保留标签中的下划线，便于馆藏编号精确匹配。scikit-bio 还提供有根与比例版本。[compare_rfd](https://scikit.bio/docs/latest/generated/skbio.tree.TreeNode.compare_rfd.html) · [Newick I/O](https://scikit.bio/docs/latest/generated/skbio.io.format.newick.html)
- ETE 的实际 CLI 工作流读取参照树和候选树，输出距离、展示边或匹配关系，也支持不同叶集和支持度过滤。本工具为相同叶集提供可以回源验真的四叶说明；异名对照和支持度筛选由输入整理者决定。[ETE compare 官方示例](https://etetoolkit.org/documentation/ete-compare/)
- 分裂不兼容研究中的定义 及定理 2.1 给出四个交集条件和共同树的存在性，是关系分类依据。论文进一步研究跨规模的分裂系统，此工具逐对比较同一批叶。[On the Comparison of Incompatibility of Split Systems Across Different Numbers of Taxa](https://link.springer.com/article/10.1007/s11538-021-00911-6)
- 文本谱系实证研究用 Parzival 与 Heinrich 抄写数据对照重建树与参照谱系，并讨论已佚文献和多源抄写的影响。它说明了回到具体文献分组的工作场景。演示只比较给定分组，不据此确定抄写方向或判断哪棵树更可信。[PLOS ONE，见图 11 和 12](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0167822)

### 输入约定与剩余不确定性

- 叶名按码点精确匹配，区分大小写、规范化形式、空格和下划线。标签用单引号包裹，内部的单引号写两次。源文件可有 UTF-8 BOM、单层或嵌套方括号注释、有符号及科学计数法枝长；分号必须存在。方括号内注释视为括号计数确定的整块文本。每文件只接受一棵树。
- 已命名内部节点、支持度、枝长以及注释中的根指示符仅作为输入元信息。零长边也按拓扑中的现有边计。若业务重视祖先方向、内部节点身份、重复名称、软硬多分叉的来源或支持度阈值，应先决定数据模型。仅凭拓扑无法确定一个多分叉是不确定还是确实同时分化。含横向连接的网络不属于本输入模型。
- 叶集差异会列出左右各自独有的名称并终止。小于四个叶时没有非平凡无根分裂；RF 为 0，这种样本无法给出四叶证书。
- 检查独有分裂的最坏代价为左独有数乘右独有数次位集操作；每次位运算随叶数增加。证书上限只限制输出和逐证书图距离复核。大型梳状树完整导出各分裂的叶名可能达到平方规模。规模实验验证了 4,572 个真实文件标签。各机构的 Newick 方言及更大、标签交错更重的输入仍待实测。

## V2 · 消除报告字段歧义

独立审查用同时包含 `"rf": 999` 和 `"rf": 2` 的报告复现误判。保留第一个值的读取器会向用户显示 999，旧验证器却会以 2 签出通过。V2 在 JSON 解码成字典之前，逐个对象检查字段名唯一性。顶层、嵌套对象以及列表中的对象都执行相同检查。交换字段顺序或使用相同值仍会给出重复字段名并退出 2。

[复验记录](evidence/v2.txt)包含九份歧义报告、原示例，以及左右两种顺序独立导出的六叶报告。后两份报告均为 RF 4、四份证书。仅改动源文件末尾换行就会触发摘要不匹配。可执行 `python3 -B acceptance.py Acceptance.test_duplicate_report_fields Acceptance.test_scoped_reports_and_both_input_orders` 回归。

## V3 · 查找散落在大树各处的修改

ETE 的逐边输出可用于检查特定参照树的匹配关系。对于特别大的共享目录树，核查者可能只需要知道哪里发生了变化。新增的差异报告跳过共有行的标签展开，保留总数、完整叶表、两侧所有独有行、稳定的分裂编号和同一组证书。它可以用原来的复验入口打开。[ETE 逐边比较示例](https://etetoolkit.org/documentation/ete-compare/)

```bash
python3 -B folio.py compare examples/left.nwk examples/right.nwk --differences-only --format json -o delta.json
python3 -B folio.py verify delta.json examples/left.nwk examples/right.nwk
python3 -B scale_experiment.py
```

为了找出真正需要做四交集检查的分裂对，程序使用每条规范侧所包含叶的最小和最大序号。如果两个闭区间没有相交，两个叶集也没有交集，这对分裂必定兼容。独有分裂的笛卡尔积超过 64 对时，程序在右侧建立以区间中点中位数为中心的平衡索引；查询左侧区间时扫描可能重叠的部分，再用原有四交集判据核实。命中按位集排序，保留旧报告的证书抽样顺序。

**实测语料。** 从 NumPy、SciPy、pandas、Matplotlib、SymPy 的已安装分发清单收集 4,572 个实际 `.py` 路径，以文件夹为内部节点。冻结的文件名清单和包版本随项目提供，重跑不必安装这些包。实验在选中的目录各取四个直属文件 a、b、c、d，分别把 ab 或 ac 结成一组，d 留在上一级。每个目录因此恰增加一个冲突；实验中的人为改编仅用作核验。两棵树保有 444 条共有分裂。[清单](evidence/scale-paths.json.gz) · [实验程序](scale_experiment.py)

| 改编目录 | RF / 冲突对 | 所有独有分裂对 → 实际候选 | 完整 → 差异报告字节 | 导出证书 |
| ---: | ---: | ---: | ---: | ---: |
| 8 | 16 / 8 | 64 → 64 | 932,974 → 207,602 | 8 |
| 325 | 650 / 325 | 105,625 → 596 | 1,067,748 → 342,284 | 12 |

第二组在本机 Linux、Python 3.12.14 上分别以新 CLI 进程运行三次。V1 完整报告的比较耗时中位数为 0.294 秒，V3 完整报告为 0.213 秒，差异报告为 0.187 秒。文件缓存及并发负载没有控制；候选数量与报告字节数是更稳定的观察。脚本对每轮报告实际调用 `verify`，断言分裂行、证书与预期一致。加上 `--keep /tmp/folio-scale` 可保留两对原树及全部输出。使用 `--cli /path/to/folio.py --full-only` 可在同一清单上运行旧版本；旧版结果文件中的 `v3_candidate_pairs` 是实验程序用新版索引作的对照计数。[V1 实测记录](evidence/scale-full-baseline.json) · [V3 实测记录](evidence/scale-results.json)

**适用边界。** 标签排序决定了剪枝效果。当每条规范侧同时含靠前和靠后的标签时，所有区间都可能重叠。验收中的交错序号用例确实保留了全部 4,900 个候选，逐对与朴素判据核对，得到相同的证书顺序。差异报告仍须为所有叶存一份目录，两种模式都须对两棵树编码。验证每份保留证书还会在原图上计算叶距，因此证书上限也影响复核时间。

## 独立评审与交付记录

[独立评审与修复复验](docs/reviews/README.md) · [运行版本及证据摘要](project.json) · [同批作品与验收](../_lab/batches/20261202-bcb7c28963/report.md)
