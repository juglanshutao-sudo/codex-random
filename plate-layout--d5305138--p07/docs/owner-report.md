# P07 V2 → V3 负责人交接报告

项目 `20261202-d5305138-P07`，目录 `plate-layout--d5305138--p07/`，负责人 `/root/p07`。当前软件 **1.1.1**，默认求解器 **structured-swaps-3**，category **C**，状态 **implemented_pending_review**。这是作者完成实现和实测后的交接，不是独立通过证书。根负责人负责不可变 Git 目标、远端保存与新的独立复审；本作者没有执行 Git，也没有编辑其他项目。

## 结论与范围

V2 两个 Minor 已修正；V3 是实际算法改进：基于真实可用孔图的连通分量方向构造、通用有界计数 CSP、可回退支持 bitset 与必要的残余行列容量传播。新初始化与原软平衡交换相接，冻结完整初始见证，独立验证初始/最终布局，并生成可打印搜索审计页。原 V1 36 测试和全部五套成品保留；当前有 **52 项测试**、**180 例独立 oracle / 17,862 个完整枚举 / 360 个策略结果一致**、**39 条实际 CLI**，以及真实安装与 PDF/SVG 检查。

最初的六个满 96/384 严格双色难例，现在六个都找到硬约束可行布局；同样软交换预算的随机初始化对照仍六个耗尽。原 384 孔 144 个生物组实例，V3 primary 的六次初始化先耗尽工作预算；二轮 refinement 的六次全部在预算内完成。额外四色 384 紧行列上限仍三次 unknown，不能宣称通用完备可行率。原 384 最终软目标本轮为 **0.181124**，历史为 **0.177460**；本轮可行性改善没有被包装成所有软分数也改善。

原恢复 V1 报告已原样存为 `docs/owner-report-v1.md`。旧 `examples/output-*`、`evidence/v1-results.json`、旧六个负探针和 `evidence/source-manifest.json` 未覆盖。1.1.0 primary 保存在 `examples/v3/output-*`、`evidence/v3/`；1.1.1 新结果只在 `examples/v3-refinement/`、`evidence/v3-refinement/`。根负责人传回的早先独立 ops 审查确曾执行，但其原始日志在第二次环境丢失时未保存；这里没有伪造那份报告或把其历史枚举数当成本轮证据。

## V2 两项修正

| 发现 | 实质修正 | 当前证据与边界 |
|---|---|---|
| P07-OPS-001 | `source_manifest.py` 改为明确的 schema-2 生产范围；排除 reviews、owner/iterations/visual、project metadata、证据和输出。新默认文件 `source-manifest-current.json`；拒绝向旧 schema 写入。 | 三项红→绿回归检查状态添加不改源码散列、源码修改会被发现、技术协议/输入仍被绑定。`evidence/v2/`。新独立复审待根负责人关闭。 |
| P07-OPS-002 | `project.json.category` 精确为 `C`。 | 元数据已更新到 1.1.1；元数据不再与源码散列形成自引用。 |

历史 schema-1 清单文件 SHA-256 仍是 `8db8e4b6dd4c20ccb2a17de4a9170074a915790e7e7b19f00498426c57b74d67`。它保留当时范围和版本，不要求对当前代码通过检查。当前 source-only 清单和根负责人的全交付 Git 快照是不同范围的标识。

## 生产实现和设计依据

| 位置 | 当前实现 |
|---|---|
| `plate_layout/feasibility.py` | 实际图分量、固定兼容方向、数量 subset-sum 与联合 cap 搜索；迭代 counted CSP；处理/生物分组/空位、可回退支持掩码、计数与邻接传播、残余容量上下界、明确节点/工作预算。 |
| `plate_layout/core.py` | 先必要检查、保留 ≤8 可用孔穷举，再结构化初始化与原交换；初始化 unknown 可继续随机兜底；任何可行初值均作为 incumbent 保留。显式 random 仍可作原对照。 |
| `plate_layout/verify.py` | 不导入求解器、normalizer 或评分函数；重建物理孔和单位，复算初始/最终约束与软目标、行列关联、所有可行候选、工作分项一致性与全部 CSV 字段。 |
| `plate_layout/io.py` / `cli.py` | 新初始化选项与独立预算；冻结完整初始布局、状态、预算和计量版本；候选 CSV 增加计量口径、回溯、剪枝；重开/选择/比较保留。 |
| `plate_layout/render.py` | 新 `feasibility.svg` / PDF 搜索页，读冻结版本的页脚；原整板、384 分区、审计和完整身份清单继续工作。 |
| `tests/` / `scripts/` | 52 unittest；不调用生产诊断的物理布局 oracle；保留旧例的按名称分轮 CLI；三阶段剖析/测量、实际安装、全页渲染和逐文件核对。 |
| `docs/v3-design.md`、`v3-validation-protocol.md`、`v3-refinement-protocol.md` | 生产改动与各阶段运行前声明的风险、方法、矩阵及拒绝条件。当前技术合约在 `docs/format.md`。 |

图构造读取实际可用顶点和物理边，不是硬编码棋盘坐标。控制、预留和边缘能切断分量，固定单位保持具体身份；不同组数量、多色、空位与生物/处理联合行列上限进入通用 CSP。生物有效键仍是 `(treatment, biological_replicate)`，不能将组数量解读为真实独立受试者数。

三项主要需求参照为实际阅读的 SSI PlatePlanner、OSAT 3.24 vignette §§2–3/手册、Opentrons well ordering/accessors；V3 另实际阅读 Berkeley CSP filtering/ordering、NetworkX 官方二分图源码与 Google CP-SAT 状态说明。确切链接、阅读范围、许可证/归属与实现差距在 `docs/references.md`。使用已知图论/CSP 方法，没有宣称新理论、运行上游对照包或复制其代码。

## 实际命令和结果

以下均在当前环境实际执行。Python 3.12.16，ReportLab 4.4.9，视觉用 Poppler、Pillow、Inkscape 1.4。未使用 pytest；未进行浏览器验证。

| 命令 | 实际结果 | 新证据 |
|---|---|---|
| `python -m unittest discover -s tests -v` | 52 通过，最终记录 1.036 秒；包括旧 V0/V1 与图/CSP、预算、固定单位、32×48、manifest 和重封伪造回归。 | `evidence/v3-refinement/tests-final.txt` |
| `python scripts/check_v3_oracle.py --out evidence/v3-refinement/oracle-final.json` | 180 例，17,862 枚举，140 可行、40 无解；auto/csp 共360结果全部一致。容量规则在可行/无解实例上实际触发。 | `oracle-final.json` / `.txt`；容量阶段另保留 `oracle-capacity.json`，原始180输入仍为 `evidence/v3/oracle-inputs.json` |
| `python scripts/measure_initializer.py --label baseline`，随后 cache-only、capacity | 同原384的六个具体初始化种子和四色压力种子0/1/2，分别实测和剖析；包含缓存前真实红灯。 | 三组 `*-measurements.json/.txt`、`*-profile.txt` 和 `regression-red.txt` |
| `python scripts/reproduce_v3.py --run-label refinement` | 39 CLI 预定退出码全部匹配；九主例 plan→validate→export，98文件逐字节重开一致，同种子完整计划一致；两证明无解、一个预算unknown；比较/选择、旧计划和原输入重跑通过。 | `results-refinement.json`、`reproduce-refinement.txt`、逐命令日志 |
| 同上脚本的重封反例 | 复制初始单位、伪造初始分数、越预算、伪造状态、分项总数、删计量口径、删审计、布尔schema等8个修改，重算SHA后仍语义拒绝。 | `initialization-adversarial.json` |
| `python -m pip install --no-deps --no-build-isolation --target tmp/v3-refinement/install .` | 真实构建与安装1.1.1。 | `install.txt` |
| `python scripts/install_smoke.py --target tmp/v3-refinement/install --work tmp/v3-refinement/installed-work --out evidence/v3-refinement/installed-smoke.json` | 模块确从安装目录导入；源码目录外 template→plan→CSV validate 通过。 | `installed-smoke.json/.txt` |
| `python scripts/audit_v3_exports.py --run-label refinement` | 12套输出110文件散列匹配，57 SVG解析；五份PDF全部57页渲染；九联系表和十独立SVG实际打开，另看两关键全尺寸PDF页。 | `export-visual-audit.json/.txt`、全部预览和 `docs/visual-review-v3.md` |
| `python scripts/source_manifest.py`，随后 `--check` | 绑定明确生产范围；最终数值见本报告末尾的冻结条目。 | `evidence/source-manifest-current.json` |

baseline 测量首次启动因测试 oracle 尚未支持标准格式的 `plate.format` 而退出；原错误在 `baseline-launch-error.txt` 保留。修正了独立 oracle 的标准尺寸解析后才实际取得 baseline 测量，未把错误日志覆盖成成功。

当前版本也重新独立验证了五份 V1 冻结方案和十一份 1.1.0 primary 方案。旧 plan 内容和单位仍可重开；因为新版候选CSV和审计说明不同，不承诺跨版本重新导出的文件与旧打印文件字节相同。同版本98文件的字节一致是单独实际检查的结论。

## 当前完整案例

所有最终布局的硬违反为0。目标是容量比例行列平方偏差及软邻接代价；行列 Cramér’s V 使用实际占用边际，两个问题仍分开。

| 案例 | 样本单位 / 生物组 | 可用 / 留空 | 目标 | 初始化 |
|---|---:|---:|---:|---|
| strict-96 | 96 / 2 | 96 / 0 | 0 | 两候选均分量构造；每个1决策/773工作。 |
| strict-384 | 384 / 2 | 384 / 0 | 0 | 两候选均分量构造；每个1决策/3,085工作。 |
| holes-96 | 56 / 2 | 56 / 0 | 0.0382653061 | 边缘、三个控制、三个预留、固定单位；两候选可行。 |
| multicolor-24 | 24 / 3 | 24 / 0 | 0.1666666667 | 三色、联合行列上限，CSP可行。 |
| biological-16 | 16 / 4 | 16 / 0 | 0.525 | 同处理的四个生物组；生物相邻/行列禁忌满足。 |
| mixed-24 | 12 / 6 | 21 / 9 | 0.2585034014 | 稀疏、控制、固定、处理和生物混合上限。 |
| disconnected-9 | 7 / 2 | 7 / 0 | 0.4081632653 | 三分量含孤立孔，3次方向决策。 |
| odd-25 | 25 / 2 | 25 / 0 | 0.192 | 13/12不同组容量、固定第7技术单位、行列上限。 |
| four-color-96 | 96 / 4 | 96 / 0 | 0 | 紧行列上限；一般CSP与容量传播。 |
| 原96输入 | 48 / 24 | 58 / 10 | 0.1300039635 | 六CSP均可行；20,000软交换/候选。 |
| 原384输入 | 288 / 144 | 304 / 16 | 0.1811239997 | 六CSP均可行；30,000软交换/候选。 |

生物-only案例同处理邻接24对是允许的软残差，行列V因只有一个处理为null；不能把它误称硬违规或完美零混杂。原96行V=0而行容量损失非0；原384本轮同处理邻接26对且同生物邻接为0，所有生物行列上限满足。

代表成品是 `examples/v3-refinement/print-original-96/plate-atlas.pdf`（8页）与 `output-strict-384/plate-atlas.pdf`（28页，包括四分区）。两份计划内容SHA分别为：

```text
original-96  60e76fd30ed66dd0a6a9f48a189f7923ea04c5115420bdd2aaf803b0f3fb0d9a
strict-384   ac011377f7d98d9a2ff44a8f4725299a201c3cf5cdc10ea2935de37d4ad4a7c2
original-384 e53d2d82f6801222c7700c1ac1b17bac623762d31ba9ab2cb8568c5e66c9d889
```

这些是计划内容散列，不是源码、Git SHA或签名；全11例散列在 `results-refinement.json`。

## 比较公平性、已知失败和性能证据

严格双色96/384的seed0/1/2对照沿用2候选×10,000软交换。随机初始化6次全search_exhausted；结构化6次全可行且目标0。结构化方法新增独立初始化预算，因此不能把它说成同总计算量或从六例推断普遍成功率。独立棋盘见证核查了96孔172条、384孔728条物理边；生产方法遍历图分量而非使用该见证代码。

原384初始化的分阶段实测如下。决策单位始终为尝试的分支替代项；工作计量在缓存阶段变更，不能用下面数值之比当作性能提升倍数。时间每种子只有一次无剖析观察，不是统计基准。

| 实现阶段 | 六种子状态 | 决策/例 | 工作/例及口径 | 无剖析墙时范围 |
|---|---|---:|---|---:|
| 1.1.0 baseline | 全unknown | 144–145 | 5,000,000，domain-scan-v1 | 1.081–1.140秒 |
| cache-only | 全feasible | 303 | 715,333–716,488，support-bitsets-v2 | 0.341–0.448秒 |
| capacity refinement | 全feasible | 303 | 1,486,456–1,554,141，support-bitsets-v2，含容量检查 | 0.308–0.331秒 |

cache-only/capacity的隔离测量在软件版本号尚未提升前执行，文件中的版本仍为1.1.0；每组另外记录实际feasibility.py源码散列来区分实现。随后1.1.1完整CLI矩阵重跑了最终算法，六个初始化的节点/工作与capacity阶段一致。

baseline剖析单独重复一次，总5.366秒，传播累计5.161秒；它不是上表墙时。capacity新增工作但本次墙时比cache-only略小，存在环境波动，不能据此推断该规则加速了这个没有触发容量剪枝的实例。真实改善是缓存使同默认预算下完成了原本只做一半的可行性构造。原384最终整CLI本轮8.005秒，仍不作跨机器承诺。

额外满384四色约束有独立 `(row+column)%4` 拉丁式可行见证，但当前CSP seed0/1/2分别在 **3,576 / 3,676 / 3,157** 决策，**5,000,000 / 5,000,000 / 4,999,996** 新工作后返回unknown；对应回溯 **1,662 / 1,704 / 1,445**、剪枝 **1,669 / 1,721 / 1,455**。最后一个还有4单位余量，是下一次字长操作放不下，不是突破预算。容量规则分别发现57/15/41次矛盾并强制2,532/2,438/3,480个域，仍不能完成。这些负结果连同cache-only更慢的压力观察均保留，不选择性删除。

## 剩余风险与下一步

1. 通用CSP仍受预算限制；残余容量是必要界，不是完整全局基数/流约束或冲突学习。密集多色问题仍需要更强推理、结构化分解或专业后端，并应继续用独立oracle防止误剪可行解。
2. 软优化仍无全局最优保证、非均匀随机化；原384分数较旧版略高是本轮已知取舍。候选均保留，使用者可比较或带原因手选，不能把版本更新等同于每个目标必然改善。
3. 独立verifier复算见证和指标，不重执行搜索轨迹，不证明记录的预算计数真实性；SHA不认证作者。完整不可行性在小例由独立枚举核查，大规模形式证明证书未实现。
4. 单板工具仍不做跨板/多协变量层化、液体体积、机器人协议、实测空间误差或统计推断。声明的生物重复不能自动推断真实独立性。
5. 输出逐文件原子，非整目录事务；中文标准CID和SVG字体回退的跨平台表现、物理打印和真实实验未验证。本轮无浏览器，也没有冒充截图。

当前请求根负责人冻结完整项目并派新的独立功能/算法/视觉审查。负责人继续承担后续发现修正；没有自签V2/V3独立通过。

## 最终源码冻结条目

当前 schema-2 清单绑定 **57 个生产源码/输入/技术文档文件**，source-only SHA-256：

```text
04a115dfea55b73d10fa1b9e08fa48d6056b99b7cff612f97d966983e8d34937
```

`python scripts/source_manifest.py --check` 已实际通过，日志 `evidence/v3-refinement/source-freeze.txt`。本报告被清单明确排除，填写这个散列不会形成自引用；后续评审可添加记录而不改变生产范围。完整交付的不可变Git提交由根负责人另行绑定。
