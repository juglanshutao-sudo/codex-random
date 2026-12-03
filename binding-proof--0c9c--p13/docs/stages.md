# 开发与验证记录

| 阶段 | 实际工作 | 可复现证据 |
|---|---|---|
| V0 | 用微型 Pratt 循环试验同级的左/右结合混排，用 CPython 检查一元负号和幂两侧的 AST。暴露弱前缀可越过祖先的右边界。 | python -B evidence/v0.py，对照 evidence/v0.txt |
| V1 | 完成运算符规格、分词、解析、从小到大枚举子树括号、删除反例和 JSON 接口。样例 2 对括号，5 条单测通过。上限为 14 个运算节点。 | evidence/v1-binding.py、v1-report.json、v1-tests.txt、v1-sha256.txt |
| V2 | /root/p10 报告非法 source 数组产生 AttributeError。入口检查 source 类型并验证顶层对象。增加数组、字典、整数、null、空串的 CLI 测试，统一为退出 2。独审者另测五种类型并关闭问题。 | evidence/v2/binding.py、v2-tests.txt、v2-sha256.txt、reviews/acceptance.md |
| V3 | 用双边界动态规划替代生产路径的组合枚举；保留穷举作为小树基线。增加可复现的阈值混排、同成本不同括号位置、重复 JSON 字段和大树测试。 | optimal.py、docs/optimality.md、verify.py、evidence/v3-checks.json |

对 14 层右嵌套加法，旧方法解析 8192 种候选文本；DP 求 29 个状态，输出均为 13 对括号。相同构造扩大到 120 层，DP 求 241 个状态，得到 119 对括号且可反解析。随机生成 120 张包含前缀、左右结合与相同优先级的表，每表分别产生 1–8 个运算符的树。960 次最少对数与穷举相等，共 1423 个删除反例，固定种子 11841。另有 9 个 CPython 子集表达式进行交叉解析。各次计时见 evidence/v3-checks.json，是记录机器上的单次测量；状态数和候选数可确定性复现。

工具和来源：Python 标准库、命令行、公开参照原文、批次安排的独立代理。源码、样本和示例自行编写，公开参照的作用及与项目之间的差距见 README。没有运行时网络依赖。
