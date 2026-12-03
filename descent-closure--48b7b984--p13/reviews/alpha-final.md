# Alpha 独立最终复验 · 终止证书

review_alpha，2026-12-03 UTC。最终读者版本 `b07611723e083d356e20b0f4de7e1298cdd5c596`。在该快照执行 `python -B reviews/alpha-check.py`、`python -B tests/test_workflow.py`（8/8），并分别运行 `python -B descent.py verify samples/shadow.json evidence/shadow-certificate.json` 和对 evidence/shadow-v3.json 的相同命令。[独立对照](alpha-check.py)

**达标。** 正守卫下 f(x)→f(0) 由未证变成 proved。对上一轮的 20 个小程序，有限状态 oracle 有环的 17 个全部仍为 criterion-unproved，其余三个均获证。weave 的闭包确需 13 个图；预算 12 与 1 留下可核查的 resource-limit，13 和 14 均为完整证书。另重放四步换位的节点 7；删除闭包项、取消严格对角、伪造自身前缀、改状态均以 2 拒绝。对首条匹配规则的消歧使 shadow 从 V1 两图未证变为 V3 一图证明，两版证书按各自语义都通过。最终 README 末段已核查，与零常数规则、排除遮蔽调用的实际行为一致。

独立验证器枚举 0/正的守卫模式，与证明器分别实现首匹配推导。任意正的常数、跨函数具体值域、未明示的来源关系仍保守处理；有限模型对照也不能替代普遍正确性证明。报告明确区分抽象缺证、预算截断与具体执行。
