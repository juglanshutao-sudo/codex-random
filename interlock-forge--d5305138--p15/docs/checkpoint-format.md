# 可恢复搜索格式与边界 / 1.1.0

## 一份检查点保存的问题

`SearchSession` 将完整拆解 BFS 与最短首抽 BFS 作为顺序执行的两个任务保存。CLI 使用 `mode=analysis`；Python API 另支持 `full`、`first`。完整搜索结束后才运行首抽任务。只完成其中一个任务时，整体状态仍为 `unknown`，`search_tasks` 保留已完成任务的结果；整体 `moves` 在两项分析完成前为空。首抽的证明、指定关键件、顺序前缀、严格递归前缀仍采用原动作语义。

检查点同时绑定：完整配方内容指纹、模式、软件版本 `1.1.0`、动作引擎版本 `integer-axial-fifo-2`、格式版本 `1`、固定的 `max_depth`、`radius`、`max_group`。配方指纹包括标题、颜色、几何、轮廓、制造参数和目标，因此改标题或公差也需要重新搜索。修订说明和 `analysis` 提示不参与内容指纹。保存的配方移除了 `analysis`，不会把证书路径当作搜索身份。

续跑只能增加资源额度，不能改变已建立的图。`resume --depth/--radius/--max-group` 是对保存值的断言。不同软件/引擎版本目前直接拒绝，没有静默迁移。改变问题时重新 `solve`。

## 状态表与原子操作

每个任务包含下列数据，全部可在解压后的 JSON 中检查。

| 字段 | 内容 |
|---|---|
| `nodes` | 按发现顺序排列的 `[active_mask, flattened_offsets, parent_index, action, depth]` |
| `queue` | 尚未开始展开的发现索引，保持 FIFO |
| `expanded_ids` | 已开始展开的索引，包含可能尚未完成的当前节点 |
| `current` | 当前节点、下一个候选游标、关键件/严格前缀策略、完整有序候选表 |
| `pending` | 已完成碰撞查询、尚未加入 visited/队列的一个完整子节点 |
| `found` / `status` | 找到的终点索引或空值；running/solved/exhausted |
| `work` | 已真正执行的图操作、候选查询、剪枝和策略检查计数 |

visited 映射无损地由 `nodes` 的状态列重建；状态发现顺序、父链和首次发现路径均保留。状态按剩余件的共同平移做规范化，已抽出件位移为零。动作编码是 `[kind, group_mask, direction_index, distance]`；kind 0 抽出、1 单位预移；方向依次 +X、−X、+Y、−Y、+Z、−Z。候选先按 ID/方向枚举合乎目标的单件抽出，再按组大小、字典序、方向枚举所有允许的真子群。每次预移和一次完整抽出都作为一条等价成本的 BFS 边。

一次原子工作只做以下三种操作之一：

1. 从 FIFO 开始一个节点的展开，检查深度与严格前缀，并建立候选序列。
2. 查询当前候选：射线抽出或一个单位的群组轴向移动；记录阻挡、半径剪枝、重复或待入队子节点。
3. 将 `pending` 子节点加入状态表/visited，记录父链，再入队或宣布找到终点。

状态额度在第三种操作前检查。这样状态预算为 1 时，已经算出的合法子节点可以保存为 `pending`；增加额度后直接入队，不重复那次碰撞查询。游标指向下一候选，所以停在节点内部也不丢工作。关闭已完成游标、切换任务、生成结果不计为图工作单位。

## 资源额度、暂停和结果

| 额度 | 计量与增加方法 |
|---|---|
| `max_nodes` | 每个任务已经开始展开的节点数；`--add-nodes` 增加两任务各自上限 |
| `max_states` | 每个任务已发现状态数，包含根；`--add-states` 增加上限 |
| `max_work` | 两任务累计原子工作总数；`--add-work` 增加共享上限 |
| `max_seconds` | 所有调用累计的主动搜索墙钟时间；`--add-seconds` 增加上限 |

已有计数从不清零。节点额度只阻止开始下一个节点，当前节点仍可继续查询到结束；需要更细粒度控制时使用工作或时间额度。时间在每个原子操作之间检查，一个原子操作或初始/恢复校验可能超过剩余时间。`pause-after N` 是本次调用额外最多执行 N 个原子工作，不更改累计资源额度；0 可保存尚未开始的完整初态。

资源耗尽分别给出 `node_budget`、`state_budget`、`work_budget`、`time_budget`，整体 `unknown, finished=false, resumable=true`。主动暂停为 `manual_pause`。固定深度/半径/群组图的所有前沿确实耗尽时，`frontier_exhausted, finished=true, resumable=false`，仍为 **unknown**；增加资源不会扩展一个已经枚举完的固定图，更改空间约束要重新建图。完整且首抽分析都完成后，才得到整体已完成结论；目标未满足与有无合法完整解是不同字段。

CLI 对正常的 `unknown` 返回 0，因为保存未知结果也是成功完成的操作。输入/检查点错误返回 2；独立 `validate` 不通过返回 1。自动化应读 JSON 的 `status/reason/finished/targets_met`。

## 工作计数与恢复成本

`units = expanded + candidate_queries + admissions`；`candidate_queries = ray_queries + group_queries`。每个候选落入 blocked、radius_clips、duplicates、admissions 或唯一 pending；没有把恢复重复校验充作新的 BFS 候选，也没有把它隐藏成零成本。

每次加载会重建差集几何缓存、visited 字典，验证父边以及必要的关键件策略。这些真实额外工作记录在 `runtime.geometry_rebuilds`、`checkpoint_loads`、`parent_edges_validated`、`policy_states_validated` 和 `setup_seconds`。初态可动性计算也属于设置时间。`strict_checks` 是严格前缀策略调用数，不是其内部每次体素对比较数。报告生成、序列化/压缩、独立轨迹检查不计入图单位；保存耗时另在 `checkpoint.save_seconds`。这些计数描述实际定义好的工作，不是总 CPU 指令、碰撞底层指令数或跨机器性能承诺。

分段与连续运行必须逐项相同的是节点发现顺序、FIFO、父链、动作、首抽结论、层级、图工作计数。墙钟时间、加载次数和重建开销应随执行方式改变。`logical_state()` 明确排除额度、时钟与恢复成本，用于可重复比较。

## 文件格式、完整性与写入

外层为 gzip，使用空文件名、固定 mtime=0、压缩等级 9。内部是 UTF-8 canonical JSON：键排序、紧凑分隔符、禁止 NaN/Infinity。封套字段为 `format`、`format_version`、`body_sha256`、`body`，其中 SHA-256 覆盖 canonical body。JSON 重复对象键、截断/损坏 gzip、不匹配 checksum、错误版本、非整数索引（含 bool/float）、非法父边、重复 visited、缺失/错序队列、错游标、工作守恒等会被拒绝。

**checksum 提供意外损坏检测，不提供身份认证。** 结构与父边校验也不是从头重放所有被拒候选的数学证明。能够改写内容并重算 checksum 的攻击者仍可能伪造遗漏过搜索历史的文件。本格式不承诺识别这种恶意重封；只恢复自己保存的可信来源文件。加载不执行 pickle 或任意代码，但这不等于任意恶意输入的通用安全解析承诺。

同一冻结 payload 在相同 gzip 实现下重复保存得到相同字节；两次真实搜索的时钟和恢复统计不同，检查点字节不保证相同。可比较数学状态摘要，不能为了 SHA 相同而删除真实时钟/工作记录。

写入在目标目录建立独占 `.文件名.lock`，检查输入文件当前 SHA，再写临时文件、flush/fsync 后 `os.replace`。两个从同一快照启动的实例可产生同样的数学结果，但先保存的实例会改变文件 SHA；后来实例不能覆盖已前进的文件，可改存新分支。另一个非空目标文件只有字节完全相同时才允许重复保存。路径别名会在 CLI 创建分支前拒绝，结果文件不能覆盖配方或输入/输出检查点。

这是本地文件系统上的排他写入/原子替换策略，不承诺分布式文件锁或断电后的目录项持久性。SIGKILL、进程崩溃可能留下锁文件；确认没有活动写者后才可删除遗留锁，原检查点仍需重新检查。该工具不自动猜测锁已失效。

## 信号及加载上限

带检查点路径的 CLI 在完成初始化/加载后输出 `Search ready`，此时 SIGINT/SIGTERM handler 已安装。handler 只设置暂停标志，搜索到下一个原子边界后保存，避免在队列修改中间抛出异步异常。初始化尚未 ready、独立验证/后续步骤、SIGKILL 或断电不在这项有序暂停承诺内。最新已完成保存的文件是恢复点，没有周期性后台自动保存。

默认最多解压 512 MiB JSON。超限会明确拒绝，可以使用 `--checkpoint-max-mib` 或 API `max_raw_bytes` 显式提高；没有静默丢节点或缩减搜索。保存端不人为裁剪状态。V3 实跑最大的 38 份检查点之一仅 54,191 字节，但这个规模不能代表任意拼图的空间复杂度。

## 可复验入口与证据

`python3 scripts/reproduce_v3.py --out-dir NEW_DIRECTORY --render --blender --video` 从三份冻结配方重做连续/分段图比较，再逐个新进程执行创作、预算暂停、恢复、信号暂停、独立验证、STL/SCAD 与媒体路线。`evidence/v3/run/commands.json` 保存实际 argv/退出码，`search-matrix.json` 保存状态/父链摘要与每个切点；`signal-pauses.json` 保存实际信号中断工作数；`budget-boundaries.json` 保留失败边界。

`tests/graph_oracle.py` 只导入 collections/itertools，独立使用显式体素占据集合、逐整数子步、自己的规范化和 FIFO。它不调用生产 BFS、Space 或碰撞表。两个人工小图、入门完整图、群组完整图及三个首抽图核对已知答案和整个发现顺序；当前无旋转/非整数转向的声明仍保留。

实现依据还包括 Python [gzip 文档](https://docs.python.org/3.12/library/gzip.html)、[signal 文档](https://docs.python.org/3.12/library/signal.html) 与 BurrTools [Solving Puzzles](https://burrtools.sourceforge.net/gui-doc/SolvingPuzzles1.html) 的版本/编辑后恢复说明。实际阅读范围见 [references.md](references.md)。
