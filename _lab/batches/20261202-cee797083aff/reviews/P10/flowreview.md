# P10 保存点外键账 · 独立实操审查

作者 `/root/p10`，普通独立审查人 `/root/flowreview`（非 Dot，未参与制作）。冻结提交 `3dbcffed5ad30571b2226c963e495fc96e1690bf`，目录 `savepoint-debt--cee797--p10`。审查 brief.json、README、migration.py、ledger.py、sqlite_oracle.py、replay.py、verify.py、samples/repair.json、shadow.json 及两份冻结轨迹。按 brief 的动作、机制和 test，检验序列中第一个失败边界、失败后事务、同名保存点选取及可修复性。

## 实操和独立已知解

- `python -B replay.py samples/repair.json --check` 第 6 步 COMMIT 报 foreign_key/commit，原事务开放；数据库差异数组为空。用 `python -B verify.py` 实跑 SQLite 3.53.1，定向 5 例、24 个约束模式、17 非法输入和 19,200 个生成操作均通过。用 `/usr/bin/python3.13 -B verify.py` 在系统 SQLite 3.46.1 再跑相同面板通过。
- 用 `python -B replay.py - --check` 输入以下七步：SAVEPOINT S，插入 child(-2⁶³, 2⁶³−1)，SAVEPOINT s，RELEASE S，RELEASE s，插入 parent(2⁶³−1)，RELEASE s。父表/列 `from/_rowid_`，子表/两列 `group/rowid/oid`。第4步仅释放较新的同名层；第5步 first_failure 为 foreign_key/outer_release，事务仍开放，可见子行、栈 [S]。第6步补父，第7步成功结束事务，`differences=[]`，CLI 0。把孩子主键单独改为 2⁶³，CLI 2，报 `operations[0].id: expected a signed 64-bit integer`。
- 另外以 `pragma_foreign_key_check`、`select`、`temp`、`main`、`rowid` 作为父表名，复跑七步，均一致。sqlite_schema 和 sqlite_master 在重放前被拒绝。

## 参照差距和复验

`sqlite_oracle.py:compare` 实测核验行、执行状态、in_transaction、违规子行和错误归类。SQLite 没有枚举保存点的 API，作者在 README 已交代。为测量“0 差异”的覆盖范围，单独重放 SAVEPOINT stage、SAVEPOINT edit，保留 SQLite 原状，在送给 compare 的末行中把正确栈 [stage,edit] 改成 [bogus]，transaction_origin 改成 begin，将 can_continue_in_transaction 改 false，所得 `differences=[]`。这是独立注入的错误，常规入口并未产生这些错值。请作者让机器报告随附所核验的字段和探针限制，至少可将 can_continue 对照实际连接状态；若扩展栈验证，应以同名和大小写后续 ROLLBACK TO/RELEASE 作为实证。复验以该变异能被检出，或输出明确列为未核验的派生字段为准。

在已约定的单连接、两表、单行修改和四类 FK 策略下，正常计算本轮通过。具体 statement_end 与 parent_action 仍依靠错误类别与声明解释。

## V3 独立复验 · 7bcc3af8c289c42d771bba3148fa1b4a9b167708

**原核验范围缺口关闭。** 重新从 stage/edit 两层输入造出初审同一末行颠倒标志与假栈；常规 compare 现在报告 can_continue_in_transaction、transaction_origin 两项差异；启用 probe_steps=[2] 同时报告 savepoints。查看新 JSON 的 coverage 和 savepoint_probes，普通模式与选中前缀的覆盖范围已区分。

**V3 真实前缀探针通过。** 以 `python -B replay.py - --probe-all` 重跑初审的 64 位极值、SQL 关键字表名及同名 S/s 七步输入。对每个前缀独立读取返回的 frames，建点步号依次为 [1]、[1]、[1,3]、[1]、[1]、[1]、[]；第 5 步外层释放失败不丢栈，第 7 步修复收束，差异空。 `python -B verify_probes.py` 和 `/usr/bin/python3.13 -B verify_probes.py` 覆盖 SQLite 3.53.1 和 3.46.1，每版 320 个前缀、544 个分支、900 次 ROLLBACK TO 和 356 次 RELEASE，均捕获重排、丢同名外层、更改大小写、虚构层四种变异。原始大小写由输入建点语句还原，存在性和先后由真实 SQL 临时分支检查；所声明范围内通过。
