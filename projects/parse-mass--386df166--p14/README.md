# Parse Mass · 句法后验谱

给定一句已切词文本和严格二元／词汇型概率文法，计算这句话的总概率、每个带标签成分出现的后验，以及每条规则的期望使用次数。全程使用 Python 3.10+ 标准库。

```sh
python3 parse_mass.py examples/ambiguous.json
python3 parse_mass.py - < examples/ambiguous.json
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v
```

示例中的三个 a 有两种二叉括号结构，每个叶子又可以由两条不同规则生成。总概率为 0.06912，跨度 [0,2) 和 [1,3) 各以 0.5 的概率出现。fork 的期望为 2，leaf-one 与 leaf-two 的期望分别为 1、2。完整输出见 [演示记录](evidence/v1-demo.json)。

## 输入

UTF-8 JSON 对象包含 start（起始标签）、tokens（按顺序排列的非空字符串数组）、rules（非空规则数组）。每条规则有唯一字符串 id、左侧标签 lhs 和概率 p。词汇规则另给 token 字符串，二元规则另给含两个已定义非终结符的 rhs 数组。两种符号通过字段区分，允许同名。允许起始标签出现在右侧。空规则、一元非终结符规则和其他形状都会报错。相同左右侧可以有不同 ID。

p 支持十进制 JSON 数字或字符串，范围为 [0,1]。每个 lhs 的权重和与 1 的容差为 1e-12，权重按原值计算。零概率规则保留其 ID，期望为零。

## 输出与数值

- partition 与 log_partition 是句子的概率及自然对数。长句可能让前者舍入到零，这时以 status 和 log_partition 判断可解析性。
- spans 列出正后验的带标签跨度。索引从零开始，右端不含，正好对应 tokens[i:j]。log_inside 为该标签生成子串的对数质量，log_outside 为补齐该节点外围到整句的对数质量。log_posterior 等于两者之和减去 log_partition。可解析时省略的成分后验为零。
- rules 按输入顺序列出 id、expected 和 log_expected。数学上的零期望用 null 表示对数。普通概率和期望输出均是双精度近似。
- 空句或无法生成的句子返回 status=unparseable，partition=0，log_partition、spans、rules 均为 null，因为条件分布无定义。有效请求退出码 0；输入格式有误退出码 2，原因写到标准错误。

## 算法与复核

先从短到长用 CKY 合并分割与规则的对数质量，再从长到短把每个父节点的外侧质量送到两个子节点。每个规则事件的后验累计到其 ID。对 n 个词、B 条二元规则，二元阶段最坏时间 O(n³B)，图表空间 O(n²N)，其中 N 是非终结符数。单棵满二叉树有 n 个词汇节点、n−1 个二元节点，所有带标签跨度后验之和应为 2n−1。

[V0 精确枚举](evidence/v0.py) 与[记录](evidence/v0.txt)以有理数列出 1 至 6 个叶子的树数及总概率。V1 测试逐树记录标签、跨度和规则，再独立计算后验与期望；另外用 Catalan 闭式检查含 32 个概率 1e-400 的叶子的输入。[研究来源](RESEARCH.md)
