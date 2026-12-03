# 撤据推断机

一位会员持有通行证。购物资格与担保资格都可以签发它。如果退货，哪条理由消失了？如果随后禁用担保规则，通行证能否用自己的存在来续期？运行这条命令，查看第二步中退回到无根状态的两个事实。

```sh
python3 -B withdraw.py explain examples/eligibility.json eligible --at 2
```

结果中的 `present` 为 false，`unrooted_cycles` 含 `["eligible","pass"]`。这组事实互相引用，但从当前根事实出发无法推出任一项。第一步之后，`sponsored` 仍能证明资格。这个案例使用自行编写的规则和虚构的事件。另一个嵌套样例可直接查看失去的根支持和保留的根支持。[实际输出](evidence/revisions/v2-nested-replay.json)

## 使用

在项目目录运行。实测 CPython 3.12.14（PSF License v2），只用标准库，支持离线运行。

```sh
# 所有事件，跟踪 eligible 的直接断言和每条推导理由
python3 -B withdraw.py replay examples/eligibility.json --watch eligible
# 事件 1 后的每条候选规则、缺失前提，以及每个有效选项的证明 DAG
python3 -B withdraw.py explain examples/eligibility.json eligible --at 1
# 在事件 2 之后增加直接断言，保存一条从该点分出的事件历史
python3 -B withdraw.py step examples/eligibility.json add eligible --at 2 --save my-session.json
# 接续已保存历史，撤回直接断言，保留整个新操作日志
python3 -B withdraw.py step my-session.json withdraw eligible --watch pass --save my-next.json
# 查看禁用或恢复规则产生的变更
python3 -B withdraw.py step my-next.json enable sponsored --save restored.json
python3 -B withdraw.py step restored.json disable sponsored --save disabled.json
# 复验，包括真实分发包样本及独立闭包计算
python3 -B verify.py
```

`--at N` 取历史的前 N 次操作，0 指初始状态。省略时使用整个历史。`step` 要求新文件名，并在完成检查后一次发布该文件。再次执行时选择新的文件名。`--watch` 可重复。所有正常输出都是 UTF-8 JSON，可重定向保存。错误信息写到 stderr，输入错误退出码为 2。

### 自带输入

保存为 `model.json`，再执行 `python3 -B withdraw.py replay model.json --watch open`。

```json
{
  "roots": ["key", "consent"],
  "rules": [{"id":"unlock", "if":["key","consent"], "then":"open"}],
  "disabled": [],
  "events": [["withdraw","key"], ["add","key"]]
}
```

事实、规则名为非空白、区分大小写的字符串。根和规则分别有自己的命名空间。每条规则具有唯一标识，合取前提至少一项，数组内重复项报错。同一结论可有多条规则。支持添加新根与撤回当前根，直接断言与推导可同时存在。重复变更幂等。禁用及启用针对已声明的规则。修改前提请编辑初始模型再回放。语义范围是有限命题正规则。否定、变量、聚合和事件副作用超出此版本范围。

### 读懂一次变更

- `added/withdrawn/retained` 比较操作前后的事实集合。`changed` 指根或开关是否改变，即使结论真值没有变化也会记录。
- `suspect_rounds` 给出内部暂撤波次。要查最终消失事实的连锁轮次，把每层与 `withdrawn` 取交集。`derived_rounds` 给出随后回补或新推导的波次。
- `watched` 对每个关注事实列出丢失、保留和新增的规则理由，以及直接断言的前后状态。`grounded` 表示这条规则的全部前提可以避开目标结论推出。每个候选给出一份无环证明，叶子是直接事实。两条候选可能共用叶子，证明表可查看这种重叠。每条末级规则给出一张证据图；整条推导的根支持由下面的最小集合独立列出。
- `requires_conclusion` 指当前前提都真，但至少一个前提的所有证明都依赖目标。`missing` 列出缺失的合取项，`disabled` 表示开关关闭。对不成立的查询，`unrooted_cycles` 沿可用规则追踪缺失前提，列出其中含环的强连通分量。环外还可能存在其他缺失前提。
- 程序对初始状态和每次变更重算正闭包以核对真值。`local_rule_visits` 只计局部维护考察的超边，`full_scan_visits` 单列独立核对成本。打印保留集合、建立索引和查询证明本身也有成本，不能从这两个数推断端到端加速。

## 追踪深层理由与最小撤回组合

用审查样例重放一次撤回。两个根 a、b 可以各自推出 z，最后由同一条规则推出 q。

```sh
python3 -B withdraw.py explain reviews/nested-support.json q --at 0
python3 -B withdraw.py replay reviews/nested-support.json --watch q
python3 -B withdraw.py prove reviews/nested-support.json q --at 0 --root b
python3 -B withdraw.py cuts examples/shared-cuts.json badge --at 0
```

- `minimal_root_supports.sets` 每行是能独自推出目标的一个当前直接根集合。去掉该行任一成员，剩余成员就不够。包含关系定义“最小”，各行的长度可以不同。启用规则固定，多种证明若用同一组根，合为一行。
- `root_support_delta` 比较前后两组最小支持。在样例里末级规则始终是 last；撤掉 a 后该字段给出 `lost=[["a"]]`、`kept=[["b"]]`。规则开关的改变也会改变最小性；一个根集合即使还能推导，也可能因为出现更小的支持而退出列表。
- `prove` 只以选定的当前直接根为前提，可多次使用 `--root`。每个结果是一张可检查的无环证明，或 `derivable=false`。例如选择 b，证据为 b → rb → z → last → q。见[实测证明](evidence/revisions/nested-b-proof.json)。
- `cuts` 求能使目标消失的包含极小撤回组合，所有其他直接根都保留。共享批准的示例有两种办法：一同撤掉 badge 和 approval，或者同时撤掉 badge、permit、waiver。它们分别有 2、3 个成员。若目标已经缺席，空组合 `[[]]` 就足够。[实测结果](evidence/revisions/shared-cuts.json)
- 每次根集合查询默认最多输出 32 组、计算 5000 次不同根子集的可达性。用 `--limit N --budget M` 改变这两个正整数。`complete=true` 表示已证明没有更多项。若发现额外解，`stop_reason="limit"`；若先用完预算，原因是 `"budget"`。未穷尽时保留的行依然有效，空结果未必表示无解。前后任一侧不完整时变化字段均为 null，并附上两侧的实际搜索结果，不把未知标为丢失。上限只作用于最小集合搜索，初始审计、事实回放、末条理由和指定根证明各自执行。

[修订记录及验证条件](docs/revisions.md) 记录了 V1 的审查反例、V2 修正、V3 反事实查询和组合压力测试。

## 机制与难点

删除时先由原闭包里实际满足的超边沿下游扩张，仍是直接断言的结论可截断失效传播。整体暂撤疑似集合后，从这些结论的入边检查未受影响的外部支持，再按新出现的事实传播。由于每次恢复都要有已成真的全部前提，失去唯一外部根的环无法自启动。若旧证明失效，则其中首个受本次变更影响的节点或它的下游必在暂撤区内；未波及部分仍有旧证明。正规则下从保留部分出发饱和，得到新最小闭包。

另一个难点是解释。简单地列出当前前提均真的规则会误认环回的规则提供独立理由。对目标 x，证明搜索暂时排除 x（包括其直接断言），在其余事实中求分层最小闭包。某规则的每个前提都能在此闭包找到，才给它记录一份以根事实结束的见证。

## 需求观察与参照

Clara 文档把退货后自动收回会员资格及后续结论列为实际规则工作流。Drools 的示例呈现了输入变化引起派生证件撤回。由这两处工作流推断，规则作者调试时需要同时知道消失的依据和仍能保住资格的依据。这里的购物案例仅承载这一问题。

| 参照与已阅部分 | 本作落实的能力 | 剩余差距 |
|---|---|---|
| [Doyle，A Truth Maintenance System，1979](https://dspace.mit.edu/entities/publication/5377b306-4ecc-4687-b1f5-78cbb4a0543a) 的报告摘要说明理由记录可服务于信念修订和解释 | 查询逐条输出根证明，变更后比较嵌套根集合，可实证选定根的推导 | 只处理正规则，尚无假设选择或依赖导向回溯 |
| [Drools Expert 5.6.0，§2.3.1](https://docs.jboss.org/drools/release/5.6.0.Final/drools-expert-docs/html_single/) 的逻辑插入、多路 justification 与公交证件示例 | 区分末级规则与全链根支持，列出可使结论撤回的最小根组合 | 命题名称标识事实，没有对象相等性、模式匹配和 agenda |
| [Clara，Truth Maintenance](https://www.clara-rules.org/docs/truthmaint/) 的购物退货、传递性撤回和无条件插入段落 | 撤回与恢复都传播到后续结论，可查触发轮次 | 购物金额需预先离散为真前提，系统没有聚合表达式 |

## 样本、协议与阶段

[实验协议](docs/protocol.md) 给出预期和失败判据。[数据来源](docs/samples.md) 记录采样、许可与投影范围。

| 阶段 | 可复现命令 | 实测及剩余差距 |
|---|---|---|
| V0 | `python3 -B experiments/probe.py` | 撤回 seed 后，入边保留法留下 a、b，从空根开始的闭包为空。[原始输出](evidence/v0.json)。这个探针只覆盖一元规则。 |
| V1 | `python3 -B verify.py` | 30 个种子、1800 次混合编辑均与独立闭包一致，校验 21600 次单事实解释。[逐次记录](evidence/trials.csv)。种子覆盖有限，规则数为 20。 |
| V1 局部性 | `python3 -B experiments/trials.py cost` | 各 256 条规则。局部撤回的链分量检查 16 条，全量索引重推 248 条。单根扇出则为 512 与 0 条。[原始计数](evidence/cost.csv)。只衡量考察次数，未做大规模耗时或内存测试。 |
| V1 外部样本 | `python3 -B withdraw.py replay examples/manifests.json --watch certifi` | 撤回 httpx 后，httpcore 的直接断言仍保住 certifi；再撤掉 httpcore 后，两者和 h11 均消失。[完整轨迹](evidence/manifests-trace.json)。采样只投影两个发行包的无条件依赖。 |

`evidence/eligibility-trace.json` 是 README 首例对应的整段回放。每个正向规则检查计作一次访问；同一规则可在不同波次重复考察。对照的索引重推与局部算法共用索引结构和正向传播实现；正确性另由遍历全部规则的同步固定点实现核对。

[独立初审、修正记录与冻结版本复验](REVIEW.md)
