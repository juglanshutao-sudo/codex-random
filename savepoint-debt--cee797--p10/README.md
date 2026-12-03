# 保存点外键账

用一个 JSON 文件重放两表 SQLite 迁移。程序从空库开始，为每条操作记录父子行、缺失的父键、事务状态和保存点栈。一次提交失败后，后面的补父、回滚或再次提交仍会执行，因此同一份轨迹能回答“哪条语句先失败”和“这时还来得及在原事务修复吗”。

## 第一次运行

需要 Python 3.11 或更新版本，使用标准库。在本目录运行下列命令。第一条只运行行集合模型，第二条在新的内存库逐步核对结果。

```sh
python3 -B replay.py samples/repair.json
python3 -B replay.py samples/repair.json --check
python3 -B replay.py samples/shadow.json --probe-step 7 --probe-step 11
python3 -B verify.py
python3 -B verify_probes.py
```

也可用 `python3 -B replay.py - --check < samples/repair.json` 从标准输入读取。标准输出为 UTF-8 JSON。退出码 0 表示已生成轨迹，允许轨迹中有预期的迁移错误。退出码 1 表示模型与 SQLite 有差异，2 表示命令或输入有误。

在专辑迁移样例中，第 3 步给曲目 1 引用了缺失的专辑 9，第 4 步的空引用则有效。第 5 步成功释放内层保存点，第 6 步 `COMMIT` 报错，并保留两行和事务。第 7 步补专辑，第 8 步提交成功。后半段把改键设为 `RESTRICT`，删除设为 `NO ACTION`。第 10 步改键立即拒绝，第 11 步删除成功，第 12 步将引用设为 NULL，第 13 步提交成功。[完整模型和数据库轨迹](evidence/repair-trace.json)

同名样例中，第 7 步 `ROLLBACK TO edit` 选中较新的 `EDIT`，保留这层保存点及更外层的 `Edit`，撤销子行 3、补父 77 和晚建的 `tail`。第 11 步直达事务保存点的释放失败，第 12 步仍能回到内层 `repair`。第 14 步提交成功。[样例与逐条 SQLite 结果](evidence/shadow-trace.json)

## 输入约定

顶层必须有 `operations` 数组，`schema` 可省略。下面的声明给出全部默认值。可修改表名、列名、检查时机，并分别设置父行删除与改键行为。

```json
{
  "schema": {
    "parent": {"table": "parent", "key": "id"},
    "child": {"table": "child", "key": "id", "reference": "p"},
    "timing": "deferred",
    "on_delete": "NO ACTION",
    "on_update": "NO ACTION"
  },
  "operations": [
    {"op": "begin"},
    {"op": "insert_child", "id": 1, "parent": 9},
    {"op": "commit"}
  ]
}
```

| `op` | 其他必填字段 | 行为 |
| --- | --- | --- |
| `begin`、`commit`、`rollback` | 无 | 显式开启、提交或整体撤销事务 |
| `savepoint`、`rollback_to`、`release` | `name` | 新建、回到或释放最近的同名保存点 |
| `insert_parent`、`delete_parent` | `id` | 插入或按主键删除父行 |
| `update_parent` | `id`、`new_id` | 将指定父行的主键改为新值 |
| `insert_child`、`update_child` | `id`、`parent` | 插入子行或修改指定子行的父键 |
| `delete_child` | `id` | 按主键删除子行 |

`timing` 接受 `immediate` 或 `deferred`。两种父键动作均接受 `NO ACTION` 或 `RESTRICT`。所有键必须是 64 位有符号整数，子行引用也允许 JSON `null`。更新或删除缺失行成功并影响零行。标识符以 ASCII 字母或下划线开始，后续可含数字；保存点匹配忽略 ASCII 大小写。父子表名须不同，子表的主键和引用列也须不同。若显式声明表，要给出该表全部字段。重复 JSON 字段、未知操作和未知参数会在重放前报错。

## 输出的读法

- `first_failure` 给出从 1 开始的步号、原操作、错误类别和边界。全程成功时为 `null`。
- `steps[].parents` 为排序后的父键，`children` 每项是 `[子键, 父键]`。每次查看的是语句执行后当前连接可见的行，包含尚未提交的修改。`violations` 逐子行保留 `child_id` 和 `missing_parent`。一条被拒绝且已撤销的写入不会在当前行中产生新欠账。
- `savepoints` 从外向内列出建立时的拼写。`transaction_origin` 为 `begin`、`savepoint` 或 `null`。`can_continue_in_transaction` 表示这条操作之后同一个事务还开着。
- 外键错误的 `boundary` 分为父键动作当场的 `parent_action`、即时声明的 `statement_end`、延迟声明在隐式事务中的 `autocommit_end`、显式 `commit` 和事务保存点的 `outer_release`。另用 `row` 标主键冲突，`transaction_control` 标事务控制错误。
- 开启 `--check` 后，`verification.sqlite_steps` 包含实际 SQL、绑定参数、SQLite 原始错误、两表行、`in_transaction` 及 `foreign_key_check` 四列。该次核验范围记录在 `verification.coverage`，范围内的差异会列入 `verification.differences`。

## 方法与适用范围

`ledger.py` 独立维护父键集合、子行映射、事务起点和各保存点的行快照。它先检查主键冲突和父键动作，再结算适用的外键边界。失败写入丢弃语句候选状态，失败提交保留当前状态。`sqlite_oracle.py` 则把相同的动作翻译成参数化 SQL，为每个场景新开 `:memory:` 数据库，显式开启外键，然后独立读取每条执行结果。

普通 `--check` 直接读取行、操作成败和事务状态。它用实际连接状态核对能否继续事务，从连接由关闭转为开启的真实语句获得事务起因，将第一条 SQLite 错误与模型的首错摘要比较。具体 FK 错误边界依照扩展错误名、失败的 SQL 及约束声明解释。单行程序能观察拒绝指令及其状态，不能测量一条 SQL 内部的时间差。普通模式在机器报告中将保存点栈标记为未独立检验。

### 用后续 SQL 还原栈

传入可重复的 `--probe-step N` 来核验第 N 步之后的保存点栈，它同时开启 `--check`。`--probe-all` 可核验短场景的每一步。检查某一步时，程序按历史上出现过的保存点名字分别建立独立内存连接，重放这一步及以前的所有语句。在每次建保存点之前更新临时表中的步号，作为该保存点将来回滚时恢复的标记。每次带标记重放都逐步核对未加标记时的原始 SQL、错误、事务状态、用户行及外键检查结果。

在每个副本上以大小写变体执行 `ROLLBACK TO` 并读取标记，再 `RELEASE` 目标，反复操作至 SQLite 返回名字不存在。按建点步号排序能恢复当前各层的次序，包括相邻同名层。步号和回滚后的行来自真实 SQLite，显示的原始大小写取自对应的输入语句。探针在单独副本中回滚，主轨迹继续按原始迁移操作演进。每个前缀需要为每个历史名字重新执行该前缀，长迁移可只选择要诊断的步号。

同名样例第 6 步后，查询 `EDIT` 第一次回到建点步 3，恢复子行 `[-4,77]`，第二次回到建点步 1，子表为空。第 11 步尝试外层释放失败后，实测仍有第 1 步的 `Edit` 和第 10 步的 `repair`。第 14 步已无可回滚的命名保存点。输出保留每次 SQL、错误、子行和标记。[四个前缀的完整探针记录](evidence/v3-shadow-probes.json)

覆盖单连接、两张行号表、每条一行、非空整数主键及可空整数外键。子表主键作为曲目标识固定，更新子行只修改其引用。通用 SQL、外部库文件、初始脏库、多行语句、级联、触发器、外部并发、复合键和事务中调整 PRAGMA 超出输入语言。快照实现适合解释迁移片段，长轨迹会保留每步全部可见行。

## 对照与复现

同一个已存在且受引用的父行，放在相同起始数据中，只切换约束声明和事务模式。延迟事务下的 `NO ACTION` 允许先删父，后续 `COMMIT` 失败并可继续；切换 `RESTRICT` 后删除本身失败。把同一事务改成即时约束会在删除语句结束时拒绝。单独测试缺父子行可见，即使父表使用 `RESTRICT`，延迟约束仍允许事务内先插入该子行。三种动作、两种时机、两种父表动作策略和两种事务模式共 24 组。[同输入对照与原始观察](evidence/policy-panel.json)

独立手算用例覆盖两种提交修复、重复回到同一保存点、空引用、零行更新及主键冲突优先级。差分生成器将相同的 32 个种子分别放入八种约束设置，每个种子 75 步。SQLite 3.53.1 共核验 19,200 个生成动作，模型与 SQLite 的可比字段一致。固定测试还拒绝了 17 组无效输入。[复验计数与逐策略错误边界分布](evidence/verification.json)

```sh
python3 -B deferred_pilot.py | cmp - evidence/deferred-pilot.json
python3 -B review_regression.py | cmp - evidence/v2-review-regression.json
python3 -B review_regression.py --probe | cmp - evidence/v3-review-regression.json
python3 -B replay.py samples/shadow.json --probe-step 6 --probe-step 7 --probe-step 11 --probe-step 14 | cmp - evidence/v3-shadow-probes.json
python3 -B verify_probes.py | cmp - evidence/v3-verification.json
python3 -B verify.py | cmp - evidence/verification.json
```

独审注入的三个错误字段曾使 V1 给出空差异。V2 在普通核验中检出事务起因和可继续标志，V3 在指定步的真实探针中额外检出假栈。64 个生成场景中核验了 320 个前缀，544 个独立重放分支实际执行 900 次后续回滚、356 次释放。SQLite 3.53.1 和 3.46.1 的正常轨迹均一致，额外的重排、同名层遗漏、错误拼写和虚构栈层四种变异均被检出。[原始问题](evidence/v1-review-reproduction.json) · [V2 回归](evidence/v2-review-regression.json) · [V3 三字段回归](evidence/v3-review-regression.json) · [另一 SQLite 版本的探针计数](evidence/v3-verification-sqlite346.json)

不同 SQLite 版本会改变版本字段，也可能改变扩展错误名或英文错误描述。跨版本请查看 `--check` 的差异数组，逐项核对。

## 资料、需求与来源

迁移需求来自 SQLite 关于先放入子行、提交失败、补父后重试的示例。原语规范还明确区分内层保存点与事务保存点，规定 `RESTRICT` 在父键动作时生效。[SQLite 外键文档 §4.2–4.3](https://www.sqlite.org/foreignkeys.html#fk_deferred)

同名匹配取最近建立的保存点，`ROLLBACK TO` 保留目标，`RELEASE` 消去目标。这些规则给出了同名样例的手算依据。[SQLite 保存点文档](https://www.sqlite.org/lang_savepoint.html)

差分比较使用表名、子行 rowid、父表和外键编号四列。缺失父键则从实查的子表行取得。[SQLite foreign_key_check](https://www.sqlite.org/pragma.html#pragma_foreign_key_check)

本项目的代码、样例、说明和实验数据均为本批原创。文档只引用官方网页来说明语义，运行时使用 Python 自带的 sqlite3 库；仓库没有分发 SQLite 源码或官方文档副本。[SQLite 权利说明](https://www.sqlite.org/copyright.html)
