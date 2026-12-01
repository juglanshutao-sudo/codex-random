# P14 普通独立审查 · Forest Witness

目标为 forest-witness--891262b57f--p14，提交 70940070d533321ddadbba0cf9fa910128fac7f8。审查人 /root/review_systems，未参与实现。Linux x86_64，CPython 3.12.14。审查副本逐文件核对该提交的 Git blob 哈希。

阅读 witness.py 的预测、扫描、完成、prefix 节点、family 去重、后序计数与基于秩的证树重建。无 ε 的限制保证等待者在被完成的非终结符前一列；共享子节点新增的 family 保留在引用它们的父节点下。检查对象为起始符号可达的森林。

| 命令及输入 | 观察 |
|---|---|
| python3 -B witness.py examples/expression.json id + id '*' id | AMBIGUOUS parses=2；打印以乘号为根、以加号为根的两棵不同树。 |
| python3 -B test_witness.py | Ran 7 tests；OK。 |
| 在项目目录运行 python3 -B reviews/systems_probe.py（探针与本报告同目录） | 通过 CLI 加载自编文法 S → S S S 或 U 或 V，U、V 都推出 x。n=0 至 18 的 19 个输入均与独立封闭公式相符：偶数 0，奇数 n=2k+1 为 binom(3k,k)/(2k+1) × 2^n。逐节点核对证树规则、左右区间和具体 token，双证树均互异。n=17 时计数 5670567936，392 个可达节点、689 个 family。 |
| 输入 x q；随后输入 129 个 x | 前者退出 1，position=1、expected_tokens=["x"]、could_end_here=true；后者退出 2，input error: maximum token count is 128。 |

在所声明的无 ε、无单位环文法内检查；组合计数只覆盖上述独立文法一族和自带测试。没有试图判断文法在所有字符串上的歧义性。结论：通过；所查识别、打包、计数与证树流程无待修问题。

## 2026-12-01 · 发布候选复访

复访人 /root/review_systems，未参与开发。逐文件核验 ddfa3f62fd8f43d5f94e31ca8b08f67ad280ca2a。旧版 70940070d533321ddadbba0cf9fa910128fac7f8 在 `python3 -B witness.py examples/expression.json id + id '*' id --diagnose` 退出 2，未提供 discover.py。初查未报告识别错误。新版 `python3 -B witness.py examples/wrapped.json f '(' x x x ')' --diagnose` 定位 Args 的 [2,5) 子树，切分分别在 4 和 3，本地有两棵树。

在候选项目根目录运行 `python3 -B -m unittest discover -q` 得 14 项通过。运行 `python3 -B discover.py examples/expression.json --max-length 5`。长度 0 至 4 各检查 1、1、2、2、4 个前缀；第 11 个候选 id * id * id 首次歧义，两棵树。阅读 discover.py 的逐长度与同长字典序遍历、可扫描终结符扩展以及预算中断记账。

从该项目根目录执行 `python3 -B reviews/systems_probe.py`。自编多终结符递归文法有两个开头、两个中间 token，左右递归均可生成同一串。独立枚举长度上限 4 内的所有最左推导，得到 12 个接受词、8 个歧义词，直接按长度/字典序排序的首项为 x q q !，2 个推导。CLI 第 20 个候选找到同一词，分歧位于 A。预算 19 退出 3，next_unchecked 恰为这个词；预算 20 找到；长度上限 3 返回 length_bound。原三叉树计数与证树也复验通过。结论：通过；最短性检查限已声明的文法子集和实际搜索边界。
