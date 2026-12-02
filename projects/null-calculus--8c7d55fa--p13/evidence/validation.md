# 复现实验

在项目根目录运行命令，记录来自 Python 3.12.14、SQLite 3.53.1，输入完全来自版本库。业务域为手工列出的候选值，结论仅覆盖这些离散取值。

| 阶段 | 命令与原始输出 | 结果 |
| --- | --- | --- |
| V0 最难假设 | `python3 -B tests/v0.py` → [v0.txt](v0.txt) | 使用手写 SELECT 交叉验证 9 个真值对的 AND、OR、NOT a、a=b 共 36 格；另一个普通查询同时取得空值行上两种投影和两种选行。 |
| V1 全路径 | `python3 -B nullcheck.py examples/shipping.json --sqlite` → [v1.txt](v1.txt) | JSON 输入、解析、穷举、两种判定、最小行、双树、人读结果和 SQLite 复核均走正式 CLI。机器输出见下方命令。 |
| V3 前置条件 | `python3 -B nullcheck.py examples/payroll-scope.json --sqlite` → [v3.txt](v3.txt) | V1 会拒绝新字段。先用三条回归记录原限制（[测试前记录](v3-before.txt)，文件路径转为相对路径），再实现前提语义、候选数、独立反例与空上下文状态。 |
| V3 域敏感性 | `python3 -B tests/domain_study.py` → [domain-study.csv](domain-study.csv) | [预先写定的实验方案](domain-study-plan.md)覆盖列可空性的 2×2 变化、工时筛选和 NOT 对筛选结论的影响。9 次调用的预期全部与枚举和 SQLite 一致。 |
| 最终回归 | `python3 -B -m unittest discover -s tests -v` → [tests.txt](tests.txt) | 38 个固定正常谓词，每个在 96 行上由 SQLite 原样解析，逐一核对投影和实际 WHERE，合计 3,648 个谓词/行组合。另测 CLI 退出码、最小反例稳定性、声明域、完整语法、空上下文及业务示例。 |

```sh
python3 -B tests/v0.py
python3 -B nullcheck.py examples/billing.json --sqlite --json
python3 -B tests/domain_study.py
python3 -B -m unittest discover -s tests -v
```

[机器可读报告](billing-report.json)显示双 NULL 的首个表达式反例与单 NULL 的首个 WHERE 反例。在缺少 NULL 的对照组，两种写法都通过；补齐两个列域后同时产生 5 行表达式差异和 4 行选行差异。对工时先做非负过滤可以改变等价判定，空上下文则单列为无可比较行。将履约筛选的两式各自取反，在相同四行数据上把 WHERE 差异数从 0 变成 1。可见只验证 WHERE 等价，不足以支持将该谓词替换进任意逻辑位置。

报告覆盖受限语法中的有限域。SQLite 复核覆盖本机该引擎和版本；测试没有验证其他引擎的方言、隐式类型转换或实际生产数据的分布。版本记录中的开发者实验与独立评审由不同环节生成。
