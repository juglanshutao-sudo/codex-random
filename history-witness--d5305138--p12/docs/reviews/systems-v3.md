# P12 独立系统最终复验 · systems-v3

## 结论、身份和证据恢复

**Verdict: pass。P12-SYS-001（Important）已独立复验关闭；没有新增开放 finding。** 此报告引用第二次文件系统丢失后新运行并实际落盘的证据，当前计数可直接从脚本/日志核验。

Reviewer `/root/review_systems`；role `ordinary`；implementation_participation=false。未参与生产实现，未改产品、作者产物、历史 systems-v1 报告或 Git；新文件仅写在本项目 systems-v3*。

此前 V3 复验实际完成，但新日志/报告在远端保存前随第二次文件系统丢失。本次不假装那些 raw 文件仍存在，也不复制其通过数；原远端保存的 V1 报告、触发器和旧失败证据保留。恢复检查点曾暂记 unable_to_verify，现由下述新实际复验取代。

| 固定字段 | 精确值 |
| --- | --- |
| reviewed_commit / reviewed_remote_commit | `a5fb2bfd4ba7f92733f80edd2d6a9c3dd68c746c` |
| reviewed_tree | `8f271f54d4304c0ac79ff075f9cabe60dae81d8a` |
| reviewed_source_sha256 | `fe03a035b7409c354c44ad326a4e97bd72e8fd1e772630c6d3202c56650487b3` |
| 完整项目树等价的此前远端版本 | `3d52f04c32a92bd41324b67fe8599c7467603468` |

使用批次 source_manifest.py 独立重算两个不可变提交，完整项目 tree 与 canonical source hash 相同；203 个来源文件与当前工作区逐项哈希相同，见 [source-binding.json](systems-v3-evidence/source-binding.json)。不绑定浮动 HEAD，也不代替根代理的发布检查。

## 原 Important finding 的本轮关闭依据

旧 [systems-v1.md](systems-v1.md) 中 Recorder 保存外部可变引用的失败模式与证据不变。原 recorder_mutation_probe.py 字节一致复制，源/复制 SHA-256 均为 `9db74019cac44808e7215ed001e6f7af939209a5ccfbe5c50f4844bff848e6ce`。新 actual argv/exit/stdout/stderr 见 [original-probe-run.json](systems-v3-evidence/original-probe-run.json)，完整前后 JSONL 与结果在 `original-recorder-output/`。

同样真实执行 write1→read1，取得 History 后只把已经完成的外部请求 value 改为 2。现在实际寄存器仍为 1，历史仍是 write1→read1，前后都为 **linearizable**，digest 都是 `49cc52941db28cd750684c4ed30f1f451e4a36d4f7edf7bd8c524fe7edb06d82`。外部 initial/result 后续变更也不影响已记录的 `{"seed":0}` / `{"snapshot":0}`。

原 probe 故意断言旧版 after 为 nonlinearizable，因此当前脚本 exit **1** 表示旧缺陷断言不再成立；必须看实际结果，不能把该 exit1 机械标为修正失败。

另本轮独立验证了嵌套数据、events/History 视图互不污染、后续调用不改旧快照、普通函数返回保持原对象身份。非法 JSON 参数在函数执行前拒绝；函数已经把实际寄存器写成 1、随后返回非 JSON 对象时，抛出采集错误并记录 **info**，没有谎称已知无效果 fail；另一 client 的真实 read1 可以由该未知效果解释。详见 `recorder-boundaries.json`、`run/unrecordable-response.jsonl` 和断言。

P12-SYS-001：Important / **closed**；owner `/root/p12`；recheck_pending=false。修正是严格 JSON value snapshot 与锁内的前缀复制；不是降低证据稳定性要求。返回 History 仍是调用者拥有的可变 JSON，应用不能在捕获瞬间并发无锁修改同一输入对象；文档明确此边界。

## 当前实际 CLI、错误和保存重开

复现入口：`python -B docs/reviews/systems-v3-evidence/recheck.py`，退出 0。**41 条实际命令、35 条独立断言均通过**；完整 argv/cwd/退出/stdout/stderr 在 [commands.json](systems-v3-evidence/commands.json)，断言在 [assertions.json](systems-v3-evidence/assertions.json)。来源先按冻结 manifest 核对再复制；完整 code/installed 临时副本成功后已清理，脚本可重建。

| 实际输入与动作 | 本轮观察 |
| --- | --- |
| 原评审 write1→write2→read1，formal minimize | 缩为单个 stale read；保存后 verify 实际检查失败历史与删除候选，共 2 次，通过。 |
| 声明 stale requires one,two | 原 3 操作保留；verify 检查最终失败与 3 个删除闭包，共 4 次，通过。 |
| 保存 projected dependencies，再次 minimize / verify | 历史 digest 和投影声明一致；未默默把不同 history 的旧声明当成有效。 |
| 新闭包结果 check→SVG | 真实 SVG XML 导出有效，不以现成图片名代替运行。 |
| one、two、stale 成环 | 根合并为同一个删除闭包；max_checks=2 恰完成初始失败和空候选成功，给正确完成标签；1 次则 incomplete 并保留已证失败。 |
| 完成报告用 1 次预算 verify | exit 2、status unknown、valid null；验证 incomplete 只确认 failing_closed_subhistory，不升级最小性。 |
| 未知 ID、自边、重复边、非数组、旧 hash、额外字段 | 都 exit 3，输入字节未改且无缩减/报告/依赖输出；输入输出同路径也拒绝。 |
| 成功输出被 max_states=0 的新运行复用 | unknown/not_attempted，旧成功 history/dependencies 被明确 no-reduced-history/no-dependencies 标记替代。 |
| 漏掉 final trial | verify exit 3，指出遗漏或重复 removal closure。 |
| 所有 ID/hash/candidate metadata 正确，但 trial 状态伪填 linearizable | verifier 真重跑后 exit 3：`claimed minimality is false: removing ['one'] still fails`。没有仅凭语法或信任状态通过。 |
| 修改保留事件 timestamp 并重算 reduced digest | verify exit 3，要求 exact original event subsequence，不能用新摘要掩盖改写。 |
| 新 minimize / verify-reduction 的插件路径 | 自写插件 import 有标记；无 allow-plugin 时两个 CLI 都拒绝且未导入，显式允许后才执行成功。 |
| 原 info-effect、guaranteed-no-effect、跨键合法历史和旧 builtin witness | 新实际运行分别 check 0/1/0，旧证书 replay 0，保持 pending/效果未知、无效果、合法分区区分。 |
| 实际 record CAS locked/racy→check，新证书 replay | locked 接受，racy 拒绝；新 locked witness 重开回放成功。 |
| 离线安装 1.1.0，换 cwd 使用已安装命令 | verify-reduction 成功；实际 import 路径属于隔离安装目录。 |

本轮另外执行针对新依赖与 Recorder 的 `python -B -m unittest test_dependencies test_record_snapshot -v`：**16 tests / 2.375s / OK**。完整日志在 commands.json 的 targeted-dependency-recorder-tests。没有为了重建旧计数重复全部未改搜索测试；旧 V1 的独立 pending/等时/分区矩阵和证人记录仍保存在历史目录。

## 新独立闭包与失败 oracle

自写五操作严格顺序寄存器历史：`a:write1; b:write2; r:read1; c:write1; z:read0`。互不重叠的区间确定唯一实时全序，因此独立直接寄存器求值即可分类全部 **32 子历史**，无需借生产 search/model 计算预期。

本轮以 **13 个五节点图**覆盖空图、链、菱形、循环、指向后续事件的保留约束，加 seed **122324** 生成的 8 个图。预期传递依赖通过独立 **Warshall 布尔矩阵**求得，不使用产品反向 DFS 计算预期。

对 **121 个闭合子集、308 次 root 删除闭包**逐项比较，全部一致；每项 retained/root/expected/actual 都保存在 [independent-matrix.json](systems-v3-evidence/independent-matrix.json) 的 closure_audit，而不只记录总数。每个实际缩减结果都独立确认闭合、仍失败；每个声称完成的单 root 闭包删除都独立确认合法。13 个报告又实际调用 verifier 重新验证。

该历史也显示局部与全局不同：formal reducer 最终保留 `c:write1,z:read0` 两操作，单独删任一都成功；但原始历史存在只保留 `r:read1` 的一操作失败子集。程序正确保持 claims_global_minimum=false、claims_causal_replay=false。当前数据不支持全局最短、唯一原因或真实实施可重放因果链的更强说法。

## 可视阅读、代码契约和边界

本评审此前已完整阅读核心源码、V3 dependencies/reduce/record/history/CLI 和手册，当前完整项目树与当时远端相同。本轮重新核对 brief/REVIEW、hash-bound 来源、原探针、实际行为和 API 调用。最早的 V1 盲读记录仍完整；丢失前也先看过 V3 closed/formal 图再读解释。本轮实际重新打开两张图：3 操作闭包版与只剩 snapshot 的 formal 版都明确标 nonlinearizable，调用区间/操作数易对比，没有可见裁切。本轮熟悉产物后的再读不冒称新的盲读，图片不被当作最小性证书，也没有浏览器截图声明。

requires[B]=[A] 是保留 B 时必须保留 A；删除 A 删除保留中的全部传递 dependents，不增加线性化边。循环表示不可分保留组，不是假设物理因果循环。声明绑定原历史 hash，标准化声明/投影分别绑定内容，真实性仍由调查者负责，不从值相等推断唯一 read-from。

缩减器只有证明候选失败才接受删除，每次成功删除后重新扫描，以应对失败谓词非单调；最终每个删除候选均证明合法才能给局部完成标签，否则 incomplete。verify-reduction 重建候选并重新跑 checker，但仍共享 parser/checker/constraint；本轮 Warshall/直接寄存器是不同算法的额外有限验证，不把 verifier 冒称所有层面完全独立的第二实现。内置 witness replay 继续是独立顺序 evaluator。

范围是当前 Linux/Python 环境的有限历史与纯规格。插件是受信任 Python，CLI wall budget 隔离不是安全沙箱，直接 API 需插件合作终止。加载/验证/持久化不属于硬实时 I/O 承诺；输入大小有上限。没有新增分布式墙钟、远端系统、物理崩溃或 Porcupine/Knossos 性能验证，也没有把穷尽否定说成独立穷尽证书。这些明确边界不替代对核心缺陷的修正。
