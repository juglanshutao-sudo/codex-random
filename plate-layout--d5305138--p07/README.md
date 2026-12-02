# 孔板排布册 · Plate Ledger

一个可以冻结、重开、逐孔核验的孔板分配工具。给定样本清单、处理组、重复关系和不可用孔位，它用固定种子的约束搜索平衡各处理在行列中的分布，保留多个候选及其评分，输出完整 CSV、SVG 和 A4 横向 PDF 图册。

**当前版本：1.1.1，V2 修正与实质 V3 已实现，等待新的独立复审。** 新版先用实际孔位图的分量构造或有界计数 CSP 寻找满足硬约束的布局，再进行软平衡优化；可行初始方案始终保留。研究、真实结果及限制见 [参考与需求](docs/references.md)、[负责人报告](docs/owner-report.md)、[迭代记录](docs/iterations.md)。历史 V1 和 1.1.0 primary 的成品、失败记录及散列均保留，新结果没有覆盖或回填这些旧文件。

![新版 96 孔的真实 PDF 渲染预览，非浏览器截图](evidence/v3-refinement/preview-print-original-96.png)

## 用途与完整流程

适合需要排 96 孔、384 孔或矩形自定义板的实验设计者：样本有重复，部分孔位已被空白/参考对照占用，边缘不可放样本，还要避免同组相邻或重复集中到同一行列。输入清单展开成可追溯的技术单位，搜索只接受满足全部硬约束的最终方案；评分显示哪些平衡目标仍有取舍。

工作流是 **输入规格 → 检查可行性的必要条件 → 求解多个候选 → 冻结 → 独立校验 → 打印/导出 → 重开或选择另一个候选**。产品形式是 CLI 和可打印图册，不依赖网页或其他项目目录。所有示例均为合成数据，没有实际生物学测量。

主要来源分别提供了真实工作流、目标函数和孔位顺序语义：[SSI PlatePlanner](https://github.com/ssi-dk/CD-MRG-PlatePlanner)、[OSAT](https://bioconductor.org/packages/release/bioc/html/OSAT.html)、[Opentrons labware](https://docs.opentrons.com/python-api/labware/)。本工具没有宣称替代它们的多板分配、协变量优化或机器人执行生态；具体阅读深度、借鉴与差距记录在 [references.md](docs/references.md)。

## 安装与第一次排板

需要 Python 3.10 或更高。求解、JSON/CSV 与 SVG 仅用标准库；PDF 使用 ReportLab 4.2–4.x。先进入本项目目录：

```bash
python3 -m pip install .
plate-ledger --version
plate-ledger plan examples/kinase-96.json --seed 20261202 --out output/my-plate
plate-ledger validate output/my-plate/plan.json --csv output/my-plate/wells.csv
```

也可从源码直接运行：

```bash
python3 -m pip install -r requirements.txt
python3 -m plate_layout template --format 96 --out my-spec.json
python3 -m plate_layout explain my-spec.json
python3 -m plate_layout plan my-spec.json --seed 42 --candidates 6 --iterations 20000 --out output/my-design
```

没有 PDF 依赖时，使用 `--formats csv,svg`。文件默认拒绝覆盖；明确需要替换自己之前生成的同一输出目录时使用 `--force`。工具只清理上一份有效 `exports.json` 所列、且属于本工具命名规则的旧导出，不删除目录中的手写笔记。文件单独原子写入；整组目录不是跨文件事务，不应在写入中途消费输出。

## 输入规格

可先生成模板再修改。下面是一份完整的小板规格：

```json
{
  "schema_version": 1,
  "name": "Pilot assay",
  "plate": {"rows": 4, "columns": 6, "plate_id": "PILOT-01"},
  "samples": [
    {"sample_id": "S-A", "label": "Shared display label", "treatment": "Vehicle", "biological_replicate": "B1", "technical_replicates": 2},
    {"sample_id": "S-B", "label": "Shared display label", "treatment": "Drug", "biological_replicate": "B1", "technical_replicates": 2}
  ],
  "reserved": ["A2"],
  "edge_exclusion": 0,
  "controls": [{"control_id": "BLANK", "kind": "blank", "wells": ["A1", "D6"]}],
  "fixed_samples": [{"sample_id": "S-A", "technical_replicate": 1, "well": "B2"}],
  "constraints": {"no_adjacent_biological": true, "max_biological_per_row": 1},
  "weights": {"row": 1, "column": 1, "adjacent_treatment": 0.35, "adjacent_biological": 1},
  "notes": "Synthetic demonstration"
}
```

标准尺寸可写 `"plate": {"format": 96}` 或 `384`；自定义范围是 1–32 行、1–48 列。行名从 A 延续到 AF；孔位严格使用 `A1` 等形式，拒绝 `a1`、`A01` 和越界坐标。

每个 `sample_id` 必须唯一，`label` 可以重复。一个记录的技术重复展开为 U0001 等稳定单位，各有从 1 开始的 `technical_replicate`。**本格式的生物重复分组键是 `(treatment, biological_replicate)`**：相同处理、相同生物标识即使分成多个样本记录，也被约束视为同一组；不同处理中的同名生物标识属于不同组。因此 `biological_units` 是声明的处理内分组数量，不是对真实独立受试者数量的判断。跨处理配对/同供体相关性需要用户另行建模，本版不计算其统计独立性。

大清单可用 `samples_csv` 替代 `samples`，路径相对于规格文件：

```csv
sample_id,label,treatment,biological_replicate,technical_replicates,source_tube
VEH-01,Specimen 01,Vehicle,BIO-01,2,TUBE-VEH-01
DRUG-01,Specimen 01,Drug,BIO-01,2,TUBE-DRUG-01
```

必需列是 `sample_id,treatment,biological_replicate,technical_replicates`，`label` 可选，其余列作为字符串元数据嵌入冻结文件；不能同时提供 `samples` 与 `samples_csv`。冻结文件包含规范化后的完整清单，重开时无需原 CSV。JSON 元数据允许有限 JSON 值。未知字段、重复 JSON 键、非有限数字、布尔冒充整数和错误 CSV 列数均会拒绝。

### 孔位与约束的含义

| 配置 | 行为 |
|---|---|
| `reserved` | 该孔不可放样本或对照。 |
| `edge_exclusion` | 样本禁用的外环数；显式固定的控制孔可位于禁区。 |
| `controls` | 固定空白、阳性、阴性或参考对照；不参加样本平衡/邻接评分。 |
| `fixed_samples` | 按样本 ID 与技术重复序号固定孔位；不能固定在样本不可用孔。 |
| `no_adjacent_treatment` | 同处理不能占据直接水平或垂直相邻的两个孔。 |
| `no_adjacent_biological` | 同处理内生物重复组不能直接水平或垂直相邻。 |
| `max_treatment_per_row/column` | 一个处理在任意行/列的样本单位上限。 |
| `max_biological_per_row/column` | 一个处理内生物重复组在任意行/列的技术单位上限。 |

对角线不算相邻；跨过空孔/对照孔也不构成相邻边。硬约束与软权重独立：例如没有启用 `no_adjacent_treatment` 时，相邻同处理可以存在但会按权重加分；启用后，任何这样的相邻边都使方案不可交付。

## 评分与诊断为何分开

令样本技术单位数为 (N)，样本可用孔总数为 (M)，处理 (g) 的数量为 (n_g)，第 (r) 行的可用容量为 (m_r)。目标为 (e_{gr}=n_g m_r/M)；列也同理。行损失是所有处理×行的平方偏差之和除以 (N)，而不是把预留较多的行错误地要求与满容量行相同。

```text
row_loss    = sum((observed[g,r] - target[g,r])²) / N
column_loss = sum((observed[g,c] - target[g,c])²) / N
objective   = w_row * row_loss + w_column * column_loss
              + (w_adj_treatment * same_treatment_edges
                 + w_adj_biological * same_biological_edges) / N
```

空样本时用分母 1，损失与边数为零。目标是分数并不意味着可实现零损失；不对称禁区、整数数量和多项约束会造成不可避免的取舍。这种容量比例最小二乘目标借鉴了 [OSAT 方法说明第 3 节](https://bioconductor.org/packages/3.24/bioc/vignettes/OSAT/inst/doc/OSAT.pdf)，本工具额外约束单板行列与物理邻接。

**Cramér's V 另外使用实际占用样本的边际计数。** 行容量目标和占用样本统计量不是同一个分母。只有至少两个非空处理与两个被占用行/列时 V 才有定义；单处理、空样本或单占用轴会返回 JSON `null` 和打印 `undefined`，不会伪装成完美零混杂。V 仅描述本次布局中的处理—位置关联。技术重复不作为独立生物观察做假设检验，工具不报告 p 值，也不声称消除了生物学偏差。

## 求解保证与失败解释

可用孔不超过 8 时默认穷举，明确报告 `global_for_declared_objective`。更大问题先建立真实可用孔图。满占用、两个互斥有效组时搜索各连通分量的两个方向，并同时满足数量、固定孔和行列上限；其他情况使用带计数、空值、可回退支持集合与残余行列容量传播的 CSP。然后运行原多起点、固定种子、温度重启的交换优化，保留最好可行方案。每个候选保存完整初始布局、初始软目标与硬违反数、搜索状态/预算/计量口径、最终布局、轨迹和派生种子。

默认每个候选额外有 20,000 个可行性决策和 5,000,000 个实现工作单位。初始化若因预算结束返回 `unknown`，仍从固定种子随机布局尝试软交换；它不被当作无解。`--initializer random` 保留 V1 的随机初始化对照；`csp` 强制通用 CSP；默认 `hybrid` 自动选择图分量或 CSP。

```bash
python3 -m plate_layout plan examples/v3/strict-384.json --seed 0 --candidates 2 --iterations 0 --out output/strict-witness
python3 -m plate_layout plan examples/v3/multicolor-24.json --initializer csp --feasibility-nodes 20000 --feasibility-work 5000000 --out output/multicolor
python3 -m plate_layout plan examples/v3/strict-96.json --initializer random --candidates 2 --iterations 10000 --failure-report output/random-failure.json --out output/random-baseline
```

第三条是明确的失败对照；在已记录的有限预算内会返回搜索耗尽。完整图、分组、容量推理和计量定义见 [format.md](docs/format.md)。新版 `support-bitsets-v2` 的工作单位与 1.1.0 的逐域扫描不同，不能用工作数之比声称加速；实际墙时单独记录，且不属于确定性计划内容。

启发式报告 `best_feasible_found_not_proven`：没有全局最优保证，也不是对全部可行布局均匀随机采样。可复现性绑定输入、软件/求解器版本、种子、预算和运行时；保存的方案本身则可不经重新求解直接核验和重开。

| 状态 | 证据与含义 |
|---|---|
| `necessary_checks_passed` | `explain` 的容量、计数上界、固定孔冲突等检查通过，仍不保证联合可行。 |
| `proven_infeasible` | 有容量/组计数/独立集/固定孔冲突证据、必要的域/容量矛盾，或完整枚举了分量方向、CSP 分支或小板分配。 |
| `search_exhausted` | 可行性初始化和后续候选交换都未在各自预算内找到可行方案；不能据此断言不存在方案。 |

V1 的 96/384 满板严格双色、种子 0/1/2 六次失败仍保留在 [旧探针结果](evidence/v3-feasibility-probe.json)。新版同矩阵六次均可行，单个连通图只需一次方向决策；原软交换预算相同，但新增初始化工作单独计算，不能叫相同总计算量。新版额外的满 384 孔四色、每行每组上限 6、每列上限 4 仍在三个种子下耗尽 5,000,000 工作预算，尽管有独立校验的拉丁式见证。这是保留的 [当前负结果](evidence/v3-refinement/extra-four-color-stress.json)，通用可行性搜索仍可能错过已知可行解。

CLI 正常成功返回 0；输入/导出错误、证明不可行或搜索耗尽返回 2；冻结方案/CSV 校验失败返回 3。`plan --failure-report failure.json` 可保存结构化失败证据。

## 冻结、重开与候选比较

```bash
python3 -m plate_layout export output/my-plate/plan.json --out output/reopened
python3 -m plate_layout export output/my-plate/plan.json --out output/column-order --csv-order column
python3 -m plate_layout compare examples/output-96/plan.json examples/output-custom/plan.json --out comparison.csv
python3 -m plate_layout select examples/output-96/plan.json --candidate 5 --reason "Prefer this feasible arrangement for manual handling" --out output/selected
```

跨不同规格比较会明确提醒目标不可直接比较；CSV 同时列出规格散列、方案散列和权重所产生的指标。手工选择只允许已有的可行候选，要求原因，保留父方案散列，并改成 `manual_candidate` 选择策略，不把手工偏好冒充自动最优。

每个输出目录包含：

| 文件 | 用途 |
|---|---|
| `plan.json` | 输入快照、展开单位、全部候选/轨迹、选择、软件信息、方案与规格 SHA-256。 |
| `wells.csv` | 每个物理孔一行，含样本/控制/预留/禁区/留空状态与明确的两种 0 基索引。 |
| `validation.json` | 独立重新计算的分数、约束和 CSV 对照结果。 |
| `candidates.csv` | 每个候选的可行性、初始与最终评分、初始化状态/节点/工作口径/回退和剪枝、关联诊断。 |
| `plate.svg` | 整板总览，A1 位于左上角；颜色之外还有处理短码。 |
| `plate-detail-*.svg` | 大于 8×12 时额外生成的 8×12 或更小分区。底部指标明确仍是整板指标。 |
| `audit.svg`、`manifest-*.svg` | 审计说明与完整样本身份清单，长字段换行而非裁去。 |
| `feasibility.svg` | 启发式方案的可行性构造、状态/预算、初始见证和工作计量说明；≤8 孔默认穷举方案无需此页。 |
| `plate-atlas.pdf` | 所有以上页合并的 A4 横向图册。 |
| `exports.json` | 本次生成文件的 SHA-256 清单。 |

CSV 默认行优先（A1,A2…），可显式改为列优先（A1,B1…）；每行始终保留孔位名及两种索引，避免与机器人 API 的 `wells()` 顺序混淆。Opentrons 的 `wells()` 与 `rows()` 顺序区别见其 [官方孔位访问说明](https://docs.opentrons.com/python-api/labware/#accessing-wells-in-labware)。本 CSV 是布局清单，不是经过机器人仿真或实机执行的移液协议。

独立校验器 `plate_layout/verify.py` 不导入求解器或评分函数；它从冻结规格重建单位、孔位、容量目标、物理邻接、分数及关联表，检查初始见证、保留的可行最优候选与全部 CSV 字段。它也核对预算总数和分项，但不重演搜索轨迹，不认证计数是否来自真实执行。测试包括修改内容后重算 SHA 的伪造，因此校验不只是在比较文件散列。SHA 是完整性校验，不是作者身份签名。

## 已执行的 V3 验证与复现

```bash
python3 -m unittest discover -s tests -v
python3 scripts/check_v3_oracle.py --out evidence/v3-recheck/oracle.json
python3 scripts/reproduce_v3.py --run-label recheck
python3 scripts/audit_v3_exports.py --run-label recheck
python3 scripts/source_manifest.py --check
```

`recheck` 应是尚未使用的名称；脚本拒绝覆盖已有整轮结果。视觉审计需要 Poppler、Pillow、Inkscape；程序功能不依赖这些复核工具。旧 `reproduce.py`/`probe_feasibility.py` 是 V1 的历史复现入口，勿用当前源码覆盖旧阶段结果；需要复现历史算法时应使用对应的冻结源码。

当前 **52 项 unittest 通过**。独立物理 oracle 在 180 个小实例上完整枚举 17,862 个单位分配，140 例可行、40 例无解；自动/强制 CSP 的 360 个结果全部一致。39 条真实 CLI 命令完成九个主案例、两份证明失败、预算 unknown、比较/选择、原输入重跑和旧版兼容；九套重开的 98 个文件逐字节一致，同种子冻结计划完全一致。八种重封 SHA 的初始化/计量伪造被拒绝。

12 套当前输出有 110 个导出散列核对成功，57 张 SVG 解析成功；五份代表性 PDF 共 57 页全部渲染并查看九张联系表及关键全尺寸页，十张独立 SVG 渲染逐张查看。安装包从源码目录外工作。具体证据见 [当前结果](evidence/v3-refinement/results-refinement.json)、[视觉观察](docs/visual-review-v3.md) 和 [负责人报告](docs/owner-report.md)。这些是作者实测，新的独立复审仍待根负责人派发。

稳定源码范围在 [source-manifest-current.json](evidence/source-manifest-current.json)：代码、测试、脚本、输入和明确列出的技术文档。评审、owner/iterations、project metadata、证据和生成物不参与源码散列，避免评审报告与其被审散列形成循环。旧 [source-manifest.json](evidence/source-manifest.json) 保留原冻结范围和字节，不能再用当前源码要求它通过。

### 代表性成品

- [实际样本结构 96 孔图册](examples/v3-refinement/print-original-96/plate-atlas.pdf)、[SVG 总览](examples/v3-refinement/print-original-96/plate.svg)、[完整清单](examples/v3-refinement/print-original-96/wells.csv)。
- [严格双色 384 孔图册（四张分区图）](examples/v3-refinement/output-strict-384/plate-atlas.pdf)、[SVG 总览](examples/v3-refinement/output-strict-384/plate.svg)。
- [含缺孔/对照/固定单位](examples/v3-refinement/output-holes-96/plate-atlas.pdf)、[多色与行列上限](examples/v3-refinement/output-multicolor-24/plate-atlas.pdf)。
- 历史兼容例：[V1 不对称自定义板](examples/output-custom/plate-atlas.pdf)、[V1 中文与重复显示名](examples/output-unicode/plate-atlas.pdf)。

## 范围与后续方向

本版只求解一张矩形板；不处理跨板均衡、多重协变量层化、液体体积、批次运行时间、空间读板信号模型或下游统计推断。它无法从不正确的样本/生物重复标识推导出真实独立性。可行性必要检查可能漏掉联合冲突，启发式可能错过存在的可行解。

PDF 拉丁字体使用 ReportLab 附带的 Vera；中文使用标准 CID 字体 STSong-Light，在本环境的 Poppler 中实际检查通过。SVG 依赖查看器的字体回退，中文 PDF 的跨平台字形表现和物理打印机输出未验证。没有浏览器、机器人、真实实验或打印机验证。

图分量构造、通用 CSP、可回退支持缓存和残余容量传播已完成，方案仍由独立校验器复算。剩余较难的问题是密集多色联合行列约束；可研究更强的全局基数/流界、冲突学习或专业求解器后端。当前没有把这些未来能力写成已支持，也没有保证新版软目标总是更低：原 384 孔同软预算下本轮为 0.181124，历史随机起点为 0.177460，硬可行初始化的改善并不等于每次软优化质量改善。

源码采用 MIT 许可。第三方依赖和字体保留各自许可证；本项目没有复制上述参考项目的源代码或实验数据。负责人 `/root/p07`，项目 `20261202-d5305138-P07`；共享登记、版本冻结和 Git 保存由批次根负责人串行负责。
