# Room Dividends · 房租差额证明

给每间房报一个自己心中的价值，看看谁住哪间、各付多少，以及搬去另一间房是否更划算。工具适合学习公平分配的租客和学生，能把每项判断导出，交给另一位读者复算。

## 在三人的合租案中试用

需要 Python 3.10 或更新版本，使用标准库。在本目录执行：

```sh
python3 room_dividends.py solve examples/courtyard.json
python3 room_dividends.py solve examples/courtyard.json --strategy baseline
python3 room_dividends.py solve examples/courtyard.json --json > certificate.json
python3 room_dividends.py verify examples/courtyard.json certificate.json
python3 -B -m unittest discover -s tests -v
```

默认方案中，阿禾住朝南房付 610 元，小林住庭院房付 540 元，宁住书房付 350 元，合计 1,500 元。阿禾若搬庭院房，净效用从 650−610＝40 元降至 540−540＝0 元，证书余量为 4,000 分。三人的净效用均为 40 元；基准价下分别为 50、70、0 元。九项计算见 [实际终端输出](evidence/demo.txt) 与 [可重开验证的 JSON](examples/courtyard.certificate.json)。

复制 [输入](examples/courtyard.json) 改写即可。people 是行，rooms 是列，各自名称唯一；values_cents 为有符号整数分；total_cents 是非负整数分。支持 1 至 12 人，一人一间。行和可以与总租不同，负估值表示入住成本。效用为报价减去该房租金。结果适用于这组报价与准线性偏好，不含押金、个人硬预算或室友组合。所有样例均为自编。

## 如何手工审计

1. 核对 assignment 是否为房间列从零开始的一个排列。最优匹配最大化估值之和，位掩码动态规划同时计数，按输入顺序取字典序最先的最优排列。空间量级包含每个状态的最优后缀，规模上限避免指数开销。
2. 设 i 分到 a，候选 b，则 p[b] ≥ p[a] + v[i,b] − v[i,a]。把该差值当成 a→b 的边权。正权环会给出更好的换房方案，最优匹配排除了这种环。Floyd 闭包 D[a,b] 给出全部路径中的最强下界。每个房间取 q[b]=max_a D[a,b]，于是 q 非负且满足所有边；任何非负可行价格逐项至少为 q。所有房间加同一个数 (总租−Σq)/人数，得到求和精确的基准房租（--strategy baseline）。
3. 检查每行 pairwise 的 own_net−other_net＝slack ≥ 0，包含每个自比较。给任意其他指派，把相应不等式求和，双方租金和抵消，便得到当前指派的估值总和最高。逐对验证自身足以核实最优性。
4. JSON 价格、效用、余量及总和均为以分计的整数或分数字符串。若总租低于 Σq，没有全非负的无嫉妒价；此时负数是需要他人补贴的金额。[补贴样例](examples/subsidy.json)

## 最大化最差净效用

默认 maximin 用一个可证上界选价。令房间 a 的住户为 i(a)，对每间 j 计算 `h[j] = min_a(v[i(a),a] − D[j,a])`。若最差净效用至少为 t，每间 a 的租金至多为其住户估值减 t。沿 j→a 反推，p[j] ≤ h[j]−t。求和得到 t ≤ (Σh−总租)/人数。取该上界，令 p[j]=h[j]−t 即可达到。闭包的路径连接性质保证 h 满足所有差约束。JSON 的 objective 保存 h（cap_cents）和 t（minimum_net），verify 重新计算它们。

实际比较住户的效用时，报价要使用可比较的基准，常见填法是每人把房间估值之和填成总租；示例 courtyard 即如此。若只给某个人的整行加同一个数，其房间偏好和基准价格保持一致，maximin 选价可能改变。在硬性要求各房非负时，若 nonnegative_prices_possible 为 true，基准定价提供可行的非负精确解。该字段仅描述精确有理数可行性。

## 整分支付与多解

[同好两人](examples/locked-cent.json) 对两间房都报价 7、5 分。两种指派同样最优。若所有人都不想换，窗边必须比内侧贵 2 分，总租 9 分唯一对应 11/2、7/2 分；分摊成 5、4 分或 6、3 分都会产生 1 分嫉妒。这里即使换人也无法整分支付。所有最优指派共享同一可行价格集合，因为任何最优指派在一组无嫉妒价下，各人换房损失均非负且总和为零。

[可取整样例](examples/roundable.json) 的相邻整分价格中存在可支付方案。工具枚举向上取整的房间集合，逐对复核，仅将通过的整分价格列为 payable。若两间房来回的最强价差相加为零，它们的相对价差被锁死。每组扣除这些固定偏移后，总租必须是各组大小最大公约数的倍数。违反该条件标为 impossible_by_congruence。

其余情形按闭包与总租算出每间整分房租的有限区间，先查附近，再检查整个区间。每次取一个价格区间的整数中点分成两半，沿所有价差传播上下界；相互抵触或总租越界的分支立即排除。若所有分支排除则为 impossible_by_search；到 4,096 个节点仍有未核实分支时明确返回 search_limit。payable 见证保持总租和无嫉妒；整分迁移可能改变精确解达到的最差净效用。有负数的结算表示该室住户需要领取补贴。

- [五人、两组](examples/farther-cents.json) 的精确价均为 6/5 分，只上下取整不能凑出总租。扩展搜索给出 3、3、0、0、0 分，仍然无嫉妒。另一种可行解是 0、0、2、2、2 分。
- [窄价差反例](examples/narrow-gap.json) 改为只差 1 分的组内/组外报价。两组各自必须同价 x、y，且 |x−y|≤1。2x+3y=6 写成 5x+3(y−x)=6；在 −1、0、1 中没有符合余数要求的 y−x。此例全局不可支付，搜索可证。

## 参照与立项

- Spliddit 的产品说明从每人对各房间的估值出发，强调可理解的公平保证。本工具据此同时交付人读计算与机器证书。[Goldman 与 Procaccia](https://procaccia.info/wp-content/uploads/2020/03/spliddit.pdf)
- Gal 等人的真实用户研究发现，即使都无嫉妒，参与者对不同价格的感受仍有差异。工具提供确定性的基准价格，并按同一输入比较最大化最差净效用的价格与证书。[IJCAI 论文](https://www.ijcai.org/proceedings/2017/678)
- OR-Tools 将整数成本矩阵与最优指派分开输出。这里保留原始整数报价，另用小规模全排列校验最优值与并列计数。[官方示例](https://developers.google.com/optimization/assignment/linear_assignment)
- Peters 的公开演示对照 maximin 与 lexislack 两种准则，解释了净效用与换房余量是两个指标。这里逐对保留余量，便于学习者辨认零余量。[演示](https://pref.tools/rent/)

P12 · G · 批次 20261202-386df166 · 负责人 /root/p12。验收覆盖小矩阵全排列、逐对不等式、可支付与不可支付反例和已保存证书。核心未知的原始实验见 [V0](evidence/v0.txt)。项目采用离线 CLI，无外部运行服务。

[各阶段与验证](evidence/stages.md) · [独立审查](reviews/p11.md)
