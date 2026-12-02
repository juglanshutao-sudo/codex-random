# Room Dividends · 房租差额证明

给每间房报一个自己心中的价值，看看谁住哪间、各付多少，以及搬去另一间房是否更划算。工具适合学习公平分配的租客和学生，能把每项判断导出，交给另一位读者复算。

## 在三人的合租案中试用

需要 Python 3.10 或更新版本，使用标准库。在本目录执行：

```sh
python3 room_dividends.py solve examples/courtyard.json
python3 room_dividends.py solve examples/courtyard.json --json > certificate.json
python3 room_dividends.py verify examples/courtyard.json certificate.json
python3 -B -m unittest discover -s tests -v
```

阿禾住朝南房付 600 元，小林住庭院房付 510 元，宁住书房付 390 元。合计 1,500 元。阿禾若搬庭院房，净效用从 650−600＝50 元降至 540−510＝30 元，证书该项余量为 2,000 分。宁对三个房间恰好无差别，余量为零也通过。九项计算见 [实际终端输出](evidence/demo.txt) 与 [可重开验证的 JSON](examples/courtyard.certificate.json)。

复制 [输入](examples/courtyard.json) 改写即可。people 是行，rooms 是列，各自名称唯一；values_cents 为有符号整数分；total_cents 是非负整数分。支持 1 至 12 人，一人一间。行和可以与总租不同，负估值表示入住成本。效用为报价减去该房租金。结果适用于这组报价与准线性偏好，不含押金、个人硬预算或室友组合。所有样例均为自编。

## 如何手工审计

1. 核对 assignment 是否为房间列从零开始的一个排列。最优匹配最大化估值之和，位掩码动态规划同时计数，按输入顺序取字典序最先的最优排列。空间量级包含每个状态的最优后缀，规模上限避免指数开销。
2. 设 i 分到 a，候选 b，则 p[b] ≥ p[a] + v[i,b] − v[i,a]。把该差值当成 a→b 的边权。正权环会给出更好的换房方案，最优匹配排除了这种环。Floyd 闭包 D[a,b] 给出全部路径中的最强下界。每个房间取 q[b]=max_a D[a,b]，于是 q 非负且满足所有边；任何非负可行价格逐项至少为 q。所有房间加同一个数 (总租−Σq)/人数，得到求和精确的房租。
3. 检查每行 pairwise 的 own_net−other_net＝slack ≥ 0，包含每个自比较。给任意其他指派，把相应不等式求和，双方租金和抵消，便得到当前指派的估值总和最高。逐对验证自身足以核实最优性。
4. JSON 价格、效用、余量及总和均为以分计的整数或分数字符串。若总租低于 Σq，没有全非负的无嫉妒价；此时负数是需要他人补贴的金额。[补贴样例](examples/subsidy.json)

## 整分支付与多解

[同好两人](examples/locked-cent.json) 对两间房都报价 7、5 分。两种指派同样最优。若所有人都不想换，窗边必须比内侧贵 2 分，总租 9 分唯一对应 11/2、7/2 分；分摊成 5、4 分或 6、3 分都会产生 1 分嫉妒。这里即使换人也无法整分支付。所有最优指派共享同一可行价格集合，因为任何最优指派在一组无嫉妒价下，各人换房损失均非负且总和为零。

[可取整样例](examples/roundable.json) 的相邻整分价格中存在可支付方案。工具枚举向上取整的房间集合，逐对复核，仅将通过的整分价格列为 payable。若两间房来回的最强价差相加为零，它们的相对价差被锁死。每组扣除这些固定偏移后，总租必须是各组大小最大公约数的倍数。违反该条件标为 impossible_by_congruence；其余未找到相邻取整的情形标为 no_adjacent_rounding，更远的整分价有待判断。

## 参照与立项

- Spliddit 的产品说明从每人对各房间的估值出发，强调可理解的公平保证。本工具据此同时交付人读计算与机器证书。[Goldman 与 Procaccia](https://procaccia.info/wp-content/uploads/2020/03/spliddit.pdf)
- Gal 等人的真实用户研究发现，即使都无嫉妒，参与者对不同价格的感受仍有差异。初版提供确定性的基准价，最差效用是后续深化对照指标。[IJCAI 论文](https://www.ijcai.org/proceedings/2017/678)
- OR-Tools 将整数成本矩阵与最优指派分开输出。这里保留原始整数报价，另用小规模全排列校验最优值与并列计数。[官方示例](https://developers.google.com/optimization/assignment/linear_assignment)
- Peters 的公开演示对照 maximin 与 lexislack 两种准则，解释了净效用与换房余量是两个指标。这里逐对保留余量，便于学习者辨认零余量。[演示](https://pref.tools/rent/)

P12 · G · 批次 20261202-386df166 · 负责人 /root/p12。验收覆盖小矩阵全排列、逐对不等式、可支付与不可支付反例和已保存证书。核心未知的原始实验见 [V0](evidence/v0.txt)。项目采用离线 CLI，无外部运行服务。
