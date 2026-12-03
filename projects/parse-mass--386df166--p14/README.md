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

V2 用 64 位十进制有效数字保存内侧、外侧及规则计数的对数。计算 logadd 时，双精度指数和 log1p 只用于 0 到 log(2) 的修正量，再把修正加入高精度主值。这样，即使先求几个约 −2.3×10¹⁶ 的对数质量，再减去同样大的 log Z，仍能保留两个同权分支各 0.5 的条件质量。log_partition_decimal 是内部近似值的十进制字符串，便于检查低阶差异；字符串中的位数不代表同等精度的数学保证。

## 查看局部歧义

```sh
python3 parse_mass.py examples/ambiguous.json --explain 0 2 S
python3 parse_mass.py examples/ambiguous.json --explain 0 3 S
python3 parse_mass.py examples/ambiguous.json --explain 0 1 S
```

第一个命令查看左侧两个 a 组成 S 的证据。在给定全句的解析中，该成分占 0.5；当它确实出现时，一定使用 fork，并在 1 处分割。所以该展开的 joint 为 0.5，conditional 为 1。第二个命令查看根，分割位置 1 与 2 各占 0.5。第三个命令查看词汇歧义，两个不同 ID 的概率分别为 1/3、2/3。[首个命令的完整输出](evidence/v3-demo.json)

explanation.events 保留每个可行的规则 ID 和 split，词汇边的 split 为 null。对于出现过的成分，所有 joint 之和是该成分在整句中的 posterior，所有 conditional 之和是 1。两个概率都有数值和自然对数，极小概率可查对数。给定可解析句子但所查成分无法出现在整树时，status=absent、posterior=0、events=null；句子无法解析时，status=unparseable、posterior 和 events 为 null。未知标签或越界区间是输入错误。

## 归属与复现

批次 `20261202-386df166`，项目 P14（G），负责人 `/root/p14`。原型、实现、输入样例和精确枚举测试均为本项目编写。可用标准库单独运行；默认模式的输出规模随有效带标签跨度数增长，局部查询只额外展开一个指定成分。当前实现逐分割扫描全部二元规则，大文法和长句的运行时间受三次项限制。[版本与验收证据](ITERATIONS.md)
