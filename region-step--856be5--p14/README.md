# Region Step

一次输入能同时推动剪辑和字幕两组状态。若父状态也想响应，究竟是谁退出？Region Step 为状态图作者重放确定性的 SCXML 控制模型。每个外部事件单独成段，列出真正执行的相容迁移、被抢占的候选、涉及的退出状态以及内部事件的消费顺序。

## 三分钟重放

需要 Python 3.9 或更新版本，仅使用标准库。从本目录运行：

```sh
python3 region_step.py examples/release.scxml --script examples/release.json
python3 region_step.py examples/release.scxml --event go --event abort --json
python3 region_step.py examples/livelock.scxml --limit 3 --json
python3 region_step.py examples/unsupported.scxml
```

示例中 `go` 让画面和字幕在同一微步分别进入 `p_stage` 与 `c_load`。画面的进入动作抛出 `picture.loaded`。无事件迁移先让画面进入 `p_check`，随后该消息才能使字幕进入 `c_check`。编辑提交 `advance`，画面叶沿祖先找到父迁移 `desk/t1`；字幕叶选中自己的 `c_check/t1`。二者均会退出 `c_check`，字幕子迁移抢占父迁移。此时叶集合为 `p_check, c_ok`。最后 `finish` 补齐两区，使模型进入 `published`。改用 `abort` 可在同一张图观察整个并行区的退出顺序。

事件文件是 UTF-8 JSON 字符串数组，例如 `["go", "advance", "finish"]`；空数组只运行初始宏步。也可以重复传 `--event`。固定模型与事件脚本可重放。输出重定向即可归档。要展开第 2 个宏步（索引 2），可选用：

```sh
python3 region_step.py examples/release.scxml --script examples/release.json --json > trace.json
python3 -c "import json; print(json.dumps(json.load(open('trace.json'))['macros'][2], indent=2))"
```

## 读取结果

| 字段 | 用途 |
|---|---|
| `status` | `stable` 表示队列已清空、可接收下一输入；`completed` 已进入顶层 final；`limit` 当前宏步超出预算；`error` 输入无效。 |
| `macros[].before/after` | 外部事件处理前、排空其后续内部工作后的活动叶。初始化的索引为 0。限步宏步的 after 为中断现场。 |
| `steps[].kind` | initial、external、internal、eventless。未触发候选的输入也有消费记录。一次有多个 selected 的记录仍只占一个微步。 |
| `candidates / selected` | 候选含 XML 行号、源、目标、最先匹配它的各叶和退出集。迁移键为源 ID 加该源内的文档序号。selected 为执行顺序。 |
| `conflicts` | 淘汰者、胜者、优先原因、双方会共同退出的状态。 |
| `ops / queue_before / queue_after` | 动作按执行次序排列。enqueue 区分 onexit、transition、onentry、initial 与 completion。internal 记录的 queue_before 包含本次队首。 |
| `leaves / shutdown` | 稳定或中断时的叶名。完成时保留顶层 final 的叶名，另列解释器关闭时的退出及动作。 |
| `unconsumed / pending_internal` | 完成或限步时尚未提交的外部输入与仍未处理的内部队列。 |

退出码 0 表示正常稳定或完成，2 表示模型、脚本或参数无效，3 表示限步。预算默认为每个宏步 256 次已执行的迁移集合；初始进入和无匹配事件的消费均不计数。超预算的候选标有 `blocked`，其动作未执行。

## SCXML 控制子集

XML 命名空间为 `http://www.w3.org/2005/07/scxml`。每个状态必须有唯一 ID，形式为 `[A-Za-z_][A-Za-z0-9_.-]*`。可用 XML 前缀。解析错误标注从 1 开始的行、列。根以外的状态最多受 XML 总嵌套深度 64 的限制。

| 元素 | 属性 | 受理的子元素和含义 |
|---|---|---|
| scxml | version 必为 1.0；可选 name、initial、datamodel（null） | 至少一个 state、parallel 或 final。name 仅作标识。 |
| state | id；可选 initial | 可嵌套 state、parallel、final；可含 transition、onentry、onexit 和一个 initial。无子状态的是原子状态。 |
| parallel | id | 一个或更多 state 或 parallel，每个子区均进入；可含 transition、onentry、onexit。 |
| final | id | onentry、onexit。顶层终止会话，普通子 final 生成 done.state.父ID；并行的最后一区完成时另生成 done.state.并行ID。 |
| initial | 无 | 必含一个只有 target 属性的 transition。该迁移可有 raise，默认进入时在父 onentry 后执行。不可与其父 state 的 initial 属性并用。 |
| transition | 可选 event、type、target | 可有有序 raise。type 为 external（默认）或 internal。省略 target 仅执行内容，退出集为空。 |
| onentry、onexit | 无 | 可以重复，每个包含零个或多个有序 raise。 |
| raise | event 必需 | 单个事件名；进入内部 FIFO 队尾。 |

initial 受理单个 ID。普通迁移可以同时指定多个正交区域内的目标，逐对校验最近公共祖先为 parallel，拒绝重复或嵌套目标。initial 必须是其所属状态的真后代，缺省值取文档顺序第一个子状态。指向深层叶时同时补齐并行祖先的其他区域。事件名由字母、数字、下划线、冒号、连字符组成的非空分段以点相连。transition 的 event 可用空白分隔多个描述符；`x`、`x.`、`x.*` 匹配 x 及其点分后缀，`*` 匹配任一具名事件；省略 event 表示无事件迁移。大小写敏感。

history、cond、数据表达式、assign、脚本、invoke、send、定时器、donedata、DOCTYPE、其他未知元素或属性均在装入时拒绝。SCXML 全量规范含另一些合法输入。本工具的适用范围是确定性的无数据控制流。

## 校验与来源

```sh
python3 evidence/v0_probe.py
python3 -B -m unittest discover -s tests -v
```

[运行轨迹 JSON](evidence/release.json) · [人类日志](evidence/release.txt) · [限步现场](evidence/limit.json) · [实验及参照](evidence/experiment.md) · [测试输出](evidence/v1-tests.txt)。

解释器、示例与文档按 MIT 发布，W3C 的两份改编测试另附其 BSD 授权。详见 [LICENSE](LICENSE) 和 [W3C 测试授权](tests/irp/LICENSE)。

## 恢复并行状态

运行 `python region_step.py examples/paired-targets.scxml --event restore`。同一迁移显式恢复两个区域的叶状态，第三个区域进入默认叶节点 quiet。多目标必须在不同的正交区域内；相同节点、祖先和后代、同一个串行区域的兄弟节点都会给出位置诊断。当前 initial 声明仍只接受一个后代。可比较[实跑轨迹](evidence/paired-targets.json)和[阶段复查](evidence/revisions.md)。

[独立评审与复验记录](reviews/README.md)
