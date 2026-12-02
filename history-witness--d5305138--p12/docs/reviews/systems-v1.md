# P12 独立系统评审 · systems-v1

## 结论和版本

**Verdict: `changes_required`。** 在独立 oracle 和手工反例上，搜索、pending/info、实时顺序、合法分区、内置证人回放及限定的一步最小化均符合声明的语义。需要修正的是采集 API 的证据稳定性：Recorder 保存用户可变对象的引用，调用结束后复用对象能改写已记录事件并翻转结论。不能将这当作“捕获有限历史”本身的正常限制。

- Reviewer：`/root/review_systems`；角色：`ordinary`；`implementation_participation=false`。
- reviewed_commit：`1477b35cd0c3319b8ad5aa85ffd20f9439a65a70`。
- reviewed_tree：`c3090dcabc94ae68596a20ef82fd7f9a0d3d2f54`。
- reviewed_source_sha256：`126d7101ba16a2490727bf766252810ccc5b11ee2b1ee76607200d1eb2831d5a`。
- reviewed_remote_commit：`ddd10428c8d7a42657bc450044866d9b9a3cea34`。

`source_manifest.py` 核对初始 111 个来源文件与工作区字节完全一致。根代理提供可检出远端版本后，本评审再次独立重算其项目 tree/source_sha256，二者与原冻结完全相同；见 [source-binding.json](systems-v1-evidence/source-binding.json) 与 [remote-source-binding.json](systems-v1-evidence/remote-source-binding.json)。评审不绑定浮动 HEAD，不宣称执行过发布。未参与作者实现或改动生产代码；新文件均为本项目规定路径中的评审证据。

## 先看实际输出

在阅读 README、设计和作者视觉理由之前，实际用 `view_image` 打开 `artifacts/pending-observed.preview.png`、`artifacts/atomic-torn-read.preview.png`。状态、调用/响应端点、info 菱形、未决虚线与 witness 序号容易区分；图例明确“圆圈是顺序，不是时间”。pending 的 inferred completion 与 deleted invocation 有文字说明。跨键图直接显示原子写与混合读值；没有裁切，页脚哈希较小但不影响主要结论。完整盲读记录见 [blind-visual-notes.txt](systems-v1-evidence/blind-visual-notes.txt)。图是 SVG 程序渲染，不是浏览器截图。

之后阅读 README、format、correctness、extensions、visual-check、所有核心 Python 模块、独立 oracle 和测试。审查重点是能否在有限预算内给出正确证据等级，以及接收/保存/重开是否维持同一历史。

## 实际端到端操作

从项目目录运行：

```bash
python -B docs/reviews/systems-v1-evidence/reproduce_review.py
```

脚本完成 **39 条实际命令**，保存真实参数、cwd、退出码和全量 stdout/stderr，见 [commands.json](systems-v1-evidence/commands.json)。另独立运行原有 unittest：31 tests / 3.757s / OK（包含作者 188 条小历史 oracle 对照、三类真实线程工作负载及阻塞插件的 wall-budget 中止）；结果在 `unit-tests.log`，没有依赖 owner-report 的通过数。

| 评审自写输入/操作 | 观察结果 | 原始证据 |
| --- | --- | --- |
| info write1，随后完成 write2，再 read1，另有无关 pending write9 | 必须把 info 的实际效果放在 write2 后；证人为 completed→uncertain→observed，删除无关 pending | `run/late-info-effect.jsonl`、`info-effect.stdout.txt` |
| 上例把 info 改为 fail | 穷尽后 nonlinearizable / 1，保证无效果与效果未知未混同 | `fail-is-no-effect.*` |
| 把未知写改为 expected0→1 的 pending CAS | 返回 1：放在 write2 前后都无法解释 read1，没有把 pending 当无条件写 | `pending-cas-state.*` |
| 只有 info/pending、state cap=0 | 合法删除全部，空 witness / linearizable；不是执行工作后越预算 | `all-pending-delete.*` |
| 所有 timestamp 都相同的顺序 write1→read0，以及相同时间的重叠版本 | 前者拒绝，后者接受；真实偏序来自记录次序 | `equal-timestamps-real-time.*`、`equal-timestamps-overlap.*` |
| `{a,b}` 与 `{b,c}` 原子写，加读 `{a:1,b:0,c:2}`、独立 d | 两个合法组件，跨键关联被传递合并，torn read拒绝 | `transitive-atomic.*` |
| 对应合法读 `{a:1,b:1,c:2}`、未触及初始 key | auto/off/no-memo 均接受；全局 witness重放，未触及初始值37保留 | `transitive-legal.*`、`partition-off.*`、`transitive-replay.*` |
| JSON + standalone witness + SVG 保存，再重新打开 replay/render | 内置 evaluator 独立标志为 true；SVG XML有效，历史哈希一致 | `run/info-analysis.json`、`run/info-witness.json`、`run/reopened.svg` |
| unknown、无证书占位、篡改证人、过期 analysis、输入覆盖、无匹配响应 | 各自返回文档约定的2/3；不把旧成功证书误当当前成功，未覆盖输入 | 同名 `budget-*`、`tampered-*`、`stale-analysis.*`、`input-clobber.*`、`invalid-history.*` |
| 实际 record queue/set 的 locked/racy，再 check | 两种 locked均接受，两个真实线程race均拒绝 | `record-*.stdout.txt`、`check-*.stdout.txt` 与 `run/*.jsonl` |
| 从隔离精确源码副本离线安装，再换 cwd check/replay | 安装命令可用，重开证书有效；安装副本和构建目录已清理 | `offline-install.*`、`installed-*.stdout.txt` |

上表所有相对证据位于 `systems-v1-evidence/`；完整自写输入和导出均保留。结果断言见 [assertions.json](systems-v1-evidence/assertions.json)。

## 独立不变量、oracle 与源码判断

### 96 个新历史、三种搜索模式与等时变换

评审自行实现直接读 raw records 的寄存器 oracle：显式枚举 optional 操作的所有子集和全部排列，然后过滤响应先于调用的实时边，使用第三套简单 read/write/CAS 顺序解释器。没有导入作者 oracle、parser、search 或模型转移来计算预期值。新 seed 12012026 生成 96 个五操作历史，混合 ok/fail/info/pending，得到 **49 可线性化、47 不可线性化**。

每个历史对 plain/off、memo/off、memo/auto 三种模式比较，共 **288 次搜索判定完全一致**，所有成功 witness再 replay。另把每个历史的所有时间戳改成同一个整数，保持文件事件顺序不变；**96 次等时变换结论不变**。完整原始矩阵保存在 [independent-matrix.json](systems-v1-evidence/independent-matrix.json)，不仅保存计数。

源码检查显示 memo 只缓存已穷尽节点，key含选中集合与完整 canonical状态；预算中断不写成失败。pending/info 没有完成边，已完成的 fail作为无效应强制步骤。仅内置 KeyedRegister 的完整访问键足迹参与分区；原子多键操作连通键，合并后校验所有全局实时边并独立重放。

### 内置回放与插件边界

除 CLI replay 外，评审在进程内临时把 `Register.transitions` 换成一调用就抛错的函数，再 replay 已存成功 witness，依然通过；随后恢复原函数，未改磁盘源码。这支持内置 replay 没有偷跑生产搜索转移的检查。它仍共享 parser/参数校验，因此不是所有层面的完全独立实现。

另交付一个评审自写的合法有限 nondeterministic 插件，两个 alternatives 返回相同字符串但分别到状态1/2，后续read2必须选状态2。未给 `--allow-plugin` 时，CLI拒绝且模块导入标记文件未出现；显式允许后搜索和回放成功，证书保存明确state2；回放正确标记 `independent_builtin_evaluator:false`。插件仍是受信任 Python，不是安全沙箱；无自动分区。证据见 `run/reviewer_plugin.py`、`plugin-*.stdout.txt`。

### 缩减器到底保证了什么

评审自写 double-CAS失败被缩到两操作，结果逐事件等于原历史的子序列；独立 oracle确认缩后仍失败、分别删除任一操作都会成功。因此此次 `one_minimal` 有实际支持。max_checks=1时返回 `incomplete` 且不接受 unknown作为删除理由。

另构造 write1→write2→read1 的 stale read。缩减器最终保留单独 read1并给出formal one-minimal；这个结果丢失产生1的write。它仍是固定initial0下的形式失败子历史，**不是同一应用执行的可重现因果解释**。作者已明确这一限制，本次不会把它当未实现的最小化功能放大，也不会宣称全局最短。原始输入、缩后文件和每次trial保存在 `run/causal-reduction-limit.jsonl`、`formal-only.jsonl`、`formal-only-report.json`。

## Finding P12-SYS-001 — Important / open

**位置：** `history_witness/record.py` 的构造函数、第19–22行 `_event` 及第41–42行 `history()`；它们保存/返回同一批嵌套可变 JSON引用，没有事件时刻的值副本。

**真实反例：** 创建初值0的简单寄存器，传入 `request={'value':1}` 调用 Recorder.call(write)，实际寄存器变成1；再用另一个client读取，真实结果为1。取得 `captured=recorder.history()` 并保存，checker接受。之后应用仅复用请求对象执行 `request['value']=2`，没有任何新的寄存器操作。

**实际结果：** 已经完成的早先 invocation 变成 write2，已经取得的 `captured` 的SHA也改变；原真实寄存器仍是1。相同执行现在被记录成 write2→read1，checker给出 nonlinearizable。可变 initial 和返回的结果对象也会事后改写对应记录。前后完整JSONL及digest见 [recorder-mutation-probe.json](systems-v1-evidence/recorder-mutation-probe.json)、[recorder-before.jsonl](systems-v1-evidence/recorder-before.jsonl)、[recorder-after.jsonl](systems-v1-evidence/recorder-after.jsonl)。独立触发脚本为 `python -B docs/reviews/systems-v1-evidence/recorder_mutation_probe.py`。为保留本次历史证据，后续重复运行默认写入 `mutation-repeat/`，也可用 `--code PROJECT --out NEW_DIRECTORY` 指定待复验来源和新的输出位置。该脚本末尾断言的是本版已观察到的失败模式；修正后此旧失败断言应不再成立。

**预期与影响：** 采集器必须记录调用与返回时刻的JSON值，应用事后复用嵌套对象不能改变过去事件。当前行为可产生错误的执行历史、变化的证据摘要，以及对真实执行的错误判定。这是捕获层数据被改写的缺陷；本次没有证明搜索器对稳定JSONL判错。

**修正建议：** 初始态、调用参数、返回值在对应事件边界冻结为独立JSON数据；`history()` 在锁下取得隔离的记录快照。回归覆盖嵌套初值/参数/结果、调用结束后对象复用、已返回 History 与 recorder 后续操作互不污染。调用事件必须仍在被测函数之前采集，不能为避免复制而改变记录区间。

**Owner：** `/root/p12`。**待复验：** open，等待作者修改和新固定提交。届时独立复跑原触发操作，要求已记录参数保持1、旧History摘要不变、checker持续接受；保留本版原问题证据并追加复验，不删除历史finding。

## V3 建议与剩余范围

上述实际 producer-loss例为 V3 的有据深化方向：可提供可选用户声明依赖或依赖闭合删除，并同时保留“纯形式1-minimal”和“满足依赖约束的失败子历史”两个不同保证。不能把依赖约束下无可删操作自动称为全局最短，也不能根据值相同自行推断唯一因果链。

本次没有运行 Porcupine/Knossos作跨工具性能比较，也没有验证分布式墙钟、远端系统或真实崩溃持久性。测试证明的是当前有限历史、所选纯规格和当前Linux/Python3.12环境。没有硬内存字节上限；CLI wall budget覆盖子进程搜索/回放，不包含所有输入输出操作。穷尽失败的诊断样例不是独立可重放的穷尽证书。所有这些边界均与README一致，不能替代对P12-SYS-001的修正。
