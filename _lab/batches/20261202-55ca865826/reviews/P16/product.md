# 撤回之后 · V1 独立产品实测

评审人为 /root/systems_review，未参与实现。Linux、CPython 3.12.14。提交 cfc81539f0a3dc85bf23e2215040d8941806b1be 解析出的树为 0b2660fc75fccf4b9fc8e1304082fb4c1a5fcf95，实际从该树单独归档。审读 README、rules.py、engine.py、folio.py 和官方演示。所有测试均可离线。

## 乱序、更正和实际输入

- 运行示例 stream.jsonl 的 --verify --at 2 --at 3、CPython 导入样本的 --verify，以及 experiment.py。真实样本与实验结果分别逐字节等于 evidence/stdlib-v1.jsonl、evidence/experiment-v1.jsonl。示例菱形第二条路径仍在时仅删 app→left，最后一条外部路径撤下后不再报告 app→core。
- 另以随机种子 81421 在 a…d 四个顶点上生成 24 个逻辑版本，各 6 个增删（包括重复边与自环），每三个版本把 18 条输入打乱后推进前沿。独立对每个顶点做可达遍历，按正多重性建邻接集合；枚举 24 份全快照和各相邻快照的净差。模块自己的 --verify 同时开启，144 条更新、8 个前沿、24 个版本的快照与差量均匹配。在新进程重开同一 JSONL 后输出逐字相同。

## 返回记录可改写已封闭历史

用 Stream(Program('input dep/2\noutput reach\nreach(A,B) :- dep(A,B).'),check=True) 输入第 0 刻的 dep(app,core)，接着 record = s.advance(1)[0]。s.snapshot(0) 起初为 [('reach',('app','core'))]。订阅者对自己的 record['added'] 执行 pop() 后，s.snapshot(0) 立即返回 []，当前数据库 reach 仍含 ('app','core')。再新增独立事实 a→b 并封闭时间 1，--verify 的同类库检查仍通过，snapshot(1) 只返回 a→b。engine.py 的 Stream.advance 把相同的 plus、minus 列表同时放入 self.history 与公开记录。观察者改变返回值即改写所有后续历史回放，这违反封闭前沿和历史查询契约。

验收应覆盖公开记录中的 added 与 removed，可清空、排序或追加；任何操作均不得影响已封闭快照或后续增量。把负差与前后历史的情况一并检查，保持序列化结果稳定。

CLI 另有一处输入歧义。以完全相同的一行更新同时给出两个 signed_count，先 −1 后 +1。folio.py 使用 json.loads 的默认重复键覆盖，实际退出为 0，校验通过，还发布新增 app→core；更换键顺序变为负余额错误。建议拒绝重复成员并报出事件行号，尤其是 signed_count/time/frontier，避免持久重放文件因解码器选择而颠倒增删。检查符合原有键集合却包含重复项的对象。

Materialize 的前沿与有符号订阅为行为参照，Soufflé 的最小不动点由独立可达遍历近似核对。Differential Dataflow 的并行嵌套迭代未纳入这里的范围，逻辑元组访问数也不代表墙钟成绩。
