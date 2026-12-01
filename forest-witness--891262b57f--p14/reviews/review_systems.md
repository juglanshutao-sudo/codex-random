# P14 普通独立审查 · Forest Witness

目标为 forest-witness--891262b57f--p14，提交 70940070d533321ddadbba0cf9fa910128fac7f8。审查人 /root/review_systems，未参与实现。Linux x86_64，CPython 3.12.14。审查副本逐文件核对该提交的 Git blob 哈希。

阅读 witness.py 的预测、扫描、完成、prefix 节点、family 去重、后序计数与基于秩的证树重建。无 ε 的限制保证等待者在被完成的非终结符前一列；共享子节点新增的 family 保留在引用它们的父节点下。检查对象为起始符号可达的森林。

| 命令及输入 | 观察 |
|---|---|
| python3 -B witness.py examples/expression.json id + id '*' id | AMBIGUOUS parses=2；打印以乘号为根、以加号为根的两棵不同树。 |
| python3 -B test_witness.py | Ran 7 tests；OK。 |
| 在项目目录运行 python3 -B /path/to/P14-probe.py（探针与本报告同目录） | 通过 CLI 加载自编文法 S → S S S 或 U 或 V，U、V 都推出 x。n=0 至 18 的 19 个输入均与独立封闭公式相符：偶数 0，奇数 n=2k+1 为 binom(3k,k)/(2k+1) × 2^n。逐节点核对证树规则、左右区间和具体 token，双证树均互异。n=17 时计数 5670567936，392 个可达节点、689 个 family。 |
| 输入 x q；随后输入 129 个 x | 前者退出 1，position=1、expected_tokens=["x"]、could_end_here=true；后者退出 2，input error: maximum token count is 128。 |

在所声明的无 ε、无单位环文法内检查；组合计数只覆盖上述独立文法一族和自带测试。没有试图判断文法在所有字符串上的歧义性。结论：通过；所查识别、打包、计数与证树流程无待修问题。
