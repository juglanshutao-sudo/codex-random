# Owner report — 拆榫工坊 V3 / 1.1.0

## 交付结论与身份

同一项目 `20261202-d5305138-P15`，类别 D，目录 `interlock-forge--d5305138--p15`，owner `/root/p15`，claim 1138。当前 **1.1.0 已实现可跨进程恢复的完整群组 BFS，待新的独立全量复验**。本 owner 未操作 Git、未修改共享索引/登记、未派生代理，也未改动独立评审者的 `creative-v1.md/.json`。

V3 解决了 V1 搜索一遇预算或进程中断就从头计算的问题。现在保存完整状态表/visited、FIFO、父链、深度、已展开顺序、当前有序候选游标、已查询未入队的 pending 子节点、完整/首抽两个任务、累计资源与真实工作。它没有把最终解另存为“恢复”，也没有把预算耗尽改名为无解。

三套原设计的数学语义、面连通件、单件与群组轴向运动、首抽/顺序/严格递归目标、独立连续扫掠/精确逆装配及整件侵蚀制造保留。新 CLI 实际创建、编辑自定义拼图，经过三次保存暂停，跨新进程恢复到完整最短路径，随后实际制造和离线渲染。交付仍是数字制造验证，不声称实体打印。

## 先行设计、来源与独立性

实现核心前冻结了 [design-v3.md](design-v3.md)，包含状态契约、主动/信号暂停、累计工作、版本/内容绑定、固定空间边界、损坏拒绝、重复恢复、检查点体积与验证矩阵。三项风险探针先真实红再绿，见 `evidence/v3/core-red.txt`、`core-first-run.txt`。

原先实际阅读的 BurrTools、Aaron Siegel/Puzzlecad、Song/Fu/Cohen-Or《Recursive Interlocking Puzzles》三组一手参照保留在 [references.md](references.md)。V3 又实际阅读 BurrTools 0.6.0 的中断保存/版本/修改后恢复说明、Python 3.12 官方 gzip 与 signal 文档。它们支持工作流与实现选择；没有复制其源码、拼图、图片或保存格式。

V3 的独立图 oracle 是 `tests/graph_oracle.py`，只导入 collections/itertools。它用显式体素集合、自己的规范化和 FIFO、逐整数子步射线，不调用生产 BFS/Space/差集碰撞表。人工小状态图以及发布设计的首抽/群组完整图使用该 oracle 交叉检查。连续轨迹验证器本来就不导入生产碰撞谓词，仍逐单位连续扫掠并反向恢复所有件。

## 核心行为与资源含义

搜索顺序固定：节点 FIFO；单件按 ID/方向枚举射线抽出；再按组大小、字典序和方向枚举真子群单位预移。原子工作分成“开始节点 / 查询候选 / 准入状态”，确保状态预算阻止准入时保存已经查询的子节点。增加预算只继续未完成工作。

完整拆解和最短首抽是两个顺序任务。一个已完成、另一个未完成时整体仍 unknown；任务明细保留已找到的路径状态。固定深度/半径/组大小的图耗尽仍为 unknown，资源增加不会偷偷放宽已经剪枝的图。改变内容、目标、问题配置或版本需要新搜索。

| 项目 | 当前实现 |
|---|---|
| 软件/引擎/格式 | 1.1.0 / integer-axial-fifo-2 / checkpoint format 1 |
| 内容绑定 | 规范配方 fingerprint，含几何、标题/颜色、制造、目标 |
| 可增加额度 | 每任务 nodes/states，会话累计 work/主动搜索秒数 |
| 主动暂停 | `--pause-after N`；0 可冻结初态；保留节点内部游标 |
| 信号暂停 | 在 `Search ready` 后实际支持 SIGINT/SIGTERM，标志触发原子边界保存 |
| 终态重复恢复 | 不执行新的 BFS 单位，不增加主动搜索时间 |
| 保存策略 | canonical JSON + SHA-256 + gzip mtime=0/无文件名；同目录临时写、fsync、原子替换 |
| 竞争/分支 | 独占写锁、输入文件 SHA compare-and-swap；过期写者另存分支 |
| 恢复成本 | geometry_rebuilds、checkpoint_loads、父边/策略校验和 setup_seconds 单列 |

`units = expanded + candidate_queries + admissions`。恢复开销不是零；没有将其混进新 BFS 工作或抹掉。strict_checks 是策略调用次数，不能当作其底层所有碰撞指令的计数。墙钟、压缩耗时、报告/验证耗时不要求与连续运行相等。精确字段、锁/信号边界和完整性范围见 [checkpoint-format.md](checkpoint-format.md)。

## 实际新运行：图、路径与层级

命令：

```bash
python3 -m unittest discover -v
python3 scripts/reproduce_v3.py --out-dir evidence/v3/run --render --blender --video
python3 scripts/verify_current_artifacts.py
```

当前完整套件为 **49 项**，包含原 25 项建模/制造/动作风险测试。第一次完整接入全部通过于 `evidence/v3/integration-green.txt`（29.544 秒）；最终源代码回归实际 49/49 通过、28.683 秒，另存 `evidence/v3/tests-final.txt`。时间是该环境观测值，不是性能比较。

| 原设计 | 首抽 / 完整层级 / 严格前缀 | 完整 BFS 展开/发现 | 完整任务 查询/入队/工作 | 首抽任务工作 | 会话总工作 |
|---|---|---:|---:|---:|---:|
| Apprentice Loop | A，1 / 1.1.1 / 1 | 3 / 6 | 31 / 5 / 39 | 8 | 47 |
| Paired Descent | A，2 / 2.1.1.1 / 0 | 47 / 287 | 3655 / 286 / 3988 | 95 | 4083 |
| Second Key | B，3 / 3.1.1.1 / 0 | 1172 / 5996 | 100537 / 5995 / 107704 | 486 | 108190 |

全部与 V1 动作序列相同。以 0、1、2、17、997、5000、50000、200000 单位切分并逐次保存/加载后，每套的完整数学状态逐项等于连续运行；发现顺序摘要、父链摘要和每个任务的工作字段一致。其逻辑状态 SHA、切点、运行开销、独立 oracle 结果和轨迹证书保存在 [search-matrix.json](../evidence/v3/run/search-matrix.json)。

两个群组作品初态没有单件可动方向；Paired Descent 先联动 A+C 沿 −Z 一次，Second Key 两次后抽 B。首抽目标是作者的约束，不是全局唯一关键件的证明。三套是首抽级别 1/2/3，严格递归前缀仍 1/0/0，未混称为论文意义的三种严格递归深度。

三条完整证书均独立连续扫掠和逆装配通过，分别实际检查 24/32/36 个往返子步，最终所有件偏移精确回零。人工两/三件小图、入门完整图、群组完整图、三套首抽图的独立 cell-set oracle 与生产发现顺序和最短动作吻合。第二关键件完整大图的分段/连续比较涵盖全部 5996 个发现状态；没有声称对所有任意输入完成形式化证明。

## 真正的新进程创作路线

[commands.json](../evidence/v3/run/commands.json) 记录逐条实际 argv、退出码、日志和时长。每条 CLI 启动新的 Python 解释器：

1. init paired-slide；revise 为 B 首抽、最小首抽级别 3、标题 Workshop restart / 40 mm study。
2. edit `(0,0,0)` 从 D 转 C，pitch=10 mm、inset=.15 mm，改 B 色为 `#126f73`；每件仍面连通。
3. states=1 搜索，43 工作单位后得到 `unknown/state_budget`，pending 为已合法查询的子节点。
4. 新进程 resume 增加 99999 状态，仅做一次 pending 准入，44 单位主动暂停；原预算快照保留。
5. 再新进程执行 5000 单位，5044 单位时保存节点内部游标。
6. 再新进程恢复，108190 单位完成；独立 validate 通过，目标满足，完整路径 3.1.1.1。
7. 单独连续 solve 的搜索任务/发现/父链摘要和工作全部相同；完成快照再次 resume 没有新 BFS 工作。
8. checkpoint-info 不改输入；不同 radius、编辑后的公差、输入检查点与结果路径别名均拒绝，不改原快照。
9. export 新 4 件 STL/SCAD，实际 OpenSCAD roundtrip，再真实 Blender、图册、影片与完整解码。

配方 [recipe.json](../evidence/v3/run/custom/recipe.json) 指纹 `ea1a943af58a1fc4ad4016a41a902bf5b75daf4374805dfc1ed5c712b9e059cf`；结果与阶段状态见 [custom-route.json](../evidence/v3/run/custom-route.json)。新名义外形 40 mm，最大制造外尺寸 39.70 mm，双面名义间隙 0.30 mm。

真实 SIGINT/SIGTERM 分别在新进程已做 1659/1139 单位时送入，均在节点内部有序保存，后续新进程恢复到 108190 单位的相同图和路径。记录在 [signal-pauses.json](../evidence/v3/run/signal-pauses.json)。具体切点取决于调度，复验应断言发生真实工作后暂停及最终一致，不能要求这些信号切点字节重现。

## 制造与实际看图

[fabrication.json](../evidence/v3/run/fabrication.json) 保存对原 11 件及新 4 件实际 STL 的独立重焊拓扑审计。15 件均闭合、单一表面连通、正体积；新 4 件使用整件 L∞ 侵蚀，内部共享面连接桥保留。新 A 件 OpenSCAD 2021.01 实际从 SCAD 输出 binary STL，体积 **9438.970289 mm³**，与直接 STL 体积差 **0**，边界一致。STL float32 往返公差仍在各 manifest 中明确记录。

新展示使用同一实际侵蚀网格：Blender 4.3.2 Cycles CPU hero；NumPy Z-buffer 图册、零件尺寸目录、分解图；FFmpeg 7.1.5 编码 1100×760、12 fps、无音轨 H.264。影片 **232 帧、19.333333 秒**，完整 decode 退出 0；实际从成片解码 0/43/61/97/162/231 帧并看六格 contact，确认两次组预移、B 抽出、后续拆解、反向插入和精确回装。

看新海报发现长标题被裁切。失败图片保留 `evidence/v3/visual-failure-poster.png`；给 serial 标题加上与其他文字相同的宽度限制，真实重渲染静态输出并再次查看，标题完整可读。静态重画保留已核验电影及其 timeline，没有将静态重画冒称再次编码影片。图册、尺寸目录、成片 contact 也已实际查看，见 [visual-review-v3.md](visual-review-v3.md) 与 [visual-check.json](../evidence/v3/visual-check.json)。

V3 还实际完整解码了两部保留 V1 影片（200/232 帧），并逐张查看三张第二恢复 hero；这些当前读取记录在 [current-artifact-check.json](../evidence/v3/current-artifact-check.json)。不声称原 V1 独立 reviewer 的丢失 raw 已被这些作者检查替代。

## 保留的失败、边界与修复

| 证据 | 真实发现及结果 |
|---|---|
| `matrix-first-run.txt` | 16 新矩阵首跑 15 通过，bool==int 类型漏检失败；精确类型修复 |
| `root-parent-red.txt` / `type-boundary-green.txt` | 根父索引 -1.0 被误接受的反例；修复后 5 项边界通过 |
| `cli-alias-red.txt` | 分支时结果 JSON 可覆盖输入 checkpoint；已在创建分支前拒绝路径别名 |
| `core-red.txt` / `core-first-run.txt` | 新恢复模块实现前的三项真实 red、实现后的 green |
| `run/budget-boundaries.json` | work=0、nodes=0、states=1、真实极小时间、depth=1、radius=0、max_group=1 均 unknown |
| `visual-failure-poster.png` | 自定义长标题实际溢出；宽度适配后重渲染看图修复 |

损坏 gzip、截断、错误 checksum、错误格式/引擎/软件版本、内容/配置变化、重复状态、错父链、队列缺失、坏游标、非有限数及计数不守恒均有实际反例。重复恢复分支结果一致，陈旧 writer 被拒绝；已完成快照恢复无新增搜索工作。原 V1 的穿越中间碰撞、错误关键件、非完整离场、假严格互锁、断开件制造等反例和原 25 项测试保留。

## 安装、冻结与恢复事实

1.1.0 wheel 位于 `evidence/v3/wheel/`；构建日志 `evidence/v3/wheel-build.txt`。`scripts/package_smoke_v3.py` 使用 `python -I`、独立安装目标、源目录之外的工作路径，断言 import 位于安装目录，逐字节比较全部随包 Python/预设文件，再从包内三预设执行 work=1→增加预算→pause17→新进程完成→独立 validate；另做 export、mesh-check、checkpoint-info。实际结果保存 `evidence/v3/package/package-smoke.json`。旧 1.0.1 wheel 和安装日志仍是历史产物，没有覆盖。

本次保存 **38 份**完整 gzip checkpoint，最大 **54,191 字节**；全部在最终加载逻辑下重新读取并验证不改输入。固定 gzip 时间戳使同一冻结 payload 可重复保存；不同真实执行的时间/恢复成本不同，不声称不同运行有同一压缩 SHA。没有为了 11 MiB 单文件上传建议裁掉节点。

原 `evidence/source-manifest.json` 保持 SHA `ec9f9bc2e79e8ab6e6a15e31fa3c681df8196cf84fe53c08d8ca1c7dfa6e8b74`，语义为历史 1.0.1 交接冻结。第二次恢复 28 项重新得到原 SHA；三 hero 新图 SHA 与旧不同，事实记录为 `evidence/v3/recovery2-artifacts.json`。原海报是旧组合产物，不声称嵌入了新 hero。当前 [current-manifest.json](../evidence/current-manifest.json) 分别列稳定源码与当前实际产物摘要，保留三图旧/新 SHA 与恢复来源。

稳定摘要排除 README、project 状态、owner/iterations、reviewer 报告、清单自身与它自己的验证报告，避免 status/review/owner 的循环依赖。文档和状态仍交付，但它们不决定稳定源码摘要。`scripts/current_manifest.py verify` 检查清单 inventory、每个字节摘要和旧清单未改；它只证明本地文件绑定，不是独立评审或发布签名。Git/远端保存由根代理负责，本 owner 不冒称已经推送。

## 限制与独立复验交接

运动模型仍是有限整数轴向平移；不含旋转、斜向/非整数转向、弹性、摩擦和制造间隙产生的额外运动。2–8 件、编辑/制造最多 4096 体素、求解最多 256 体素。层级最短性限定在声明动作/目标/组大小与搜索范围内。网格审计针对本工具生成的正交边界，不是任意三角汤的通用全局自交证明。空腔导致多边界分量时保守拒绝。

checkpoint SHA 检测意外损坏，不认证发布者。知道格式并重封 checksum 的攻击者仍可能伪造缺失搜索历史；父边检查不重放所有曾被拒候选。只恢复可信来源的本工具快照。信号有序暂停在 ready 之后、原子边界处理；SIGKILL/断电/初始化未完成不保证落盘进度。本地锁与原子 replace 不承诺分布式文件系统一致性或断电目录项持久性；真实加载/保存也有额外成本。

待 root 冻结本目录后交原 creative reviewer 独立重做：固定图最短性与未知语义、节点内部 pending 恢复、独立 oracle 分离、坏快照/旧 writer、真实新进程 author→resume→validate、整件侵蚀/连续碰撞/逆装配、安装包与当前媒体。当前状态保持 **pending**。本报告是作者证据与边界声明，不自行签署独立通过。
