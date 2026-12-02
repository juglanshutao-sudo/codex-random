# Station Influence · 删站影响账本

从一组有序测站中删掉某个站点的全部读数，其他站点的拟合值会移动多少？本工具逐站重拟合，对剩余站点的最大绝对位移排序，并列出影响传播到了哪些站。输入可以是同一传感器的一组有序标定档位。输出衡量计算上的敏感性；高位移本身不足以判定仪器故障。

## 运行样例

在本目录下使用 Python 3.10+，只需标准库。已在 Linux、Python 3.12.14 实跑。

```sh
python3 -B ledger.py influence leverage.csv --summary
python3 -B ledger.py influence leverage.csv --station 2
python3 -B ledger.py influence leverage.csv > all-stations.json
python3 -B ledger.py panel new-results
./verify.sh
```

UTF-8 CSV 表头为 x,y。x 标识站点及其顺序，y 为一次读数。会先聚合相同 x 的全部行，至少需要两个不同站点。每个站以实测次数加权。数据必须是有限 binary64，可无序。实验输出目录须尚不存在。

样例的四个读数为 [2,10,−2,5]，原拟合为 [2,4,4,5]。删除站 2 的 −2 后，完整重拟合得到 [2,7.5,7.5]，原区块以外的站 3 也从 5 升到 7.5。只在原区块重算并限制在两侧边界间，结果是 [2,5,5]。样例中影响最大的实际是站 1，它的删除使幸存站最大移动 4。参数 `--station 2` 保留完整排名，仅展开这一站的逐站详情。[运行输出](evidence/leverage.json)

## 读懂输出

- maximum_displacement 是幸存站全部位移绝对值的最大值。按精确分数从大到小排序，等分时用站点坐标升序。maximum_within_tolerance 标记距最高分 1e-12 内的站，tied_maximum 表示满足这个容差的站至少有两个。
- outside_original_pool 统计超出被删站原拟合常值区块的已改变站点，furthest_steps 给出按原顺序跨越的最远档数。每行 survivors 同时列出原拟合、完整重拟合、受限局部估计与有符号位移。
- local_maximum_error 是局部修补与完整重拟合在幸存站上的最大绝对差。拟合、比较和位移计算都使用对已读入浮点数的精确有理数运算。交互 JSON 通常显示舍入的浮点值，超出表示范围或会下溢到零的非零量显示为分数字符串。面板 CSV 留存精确分数。使用 --summary 只输出排名；使用 --station X 输出排名及指定站详情。两种模式保留 O(K) 个站与结果记录。默认完整矩阵保留 O(K²) 个记录。三种模式均逐站做全局重拟合，运行时间仍按 O(K²) 次有理数操作增长，整数位数影响单步成本。

在固定 160 站、25,440 个幸存站比较的非等权样例上，单站详情模式的新旧排序和全部详情 JSON 的 SHA-256 相同。使用 tracemalloc 测得 Python 分配峰值由 5,624,939 B 降至 266,075 B，单次开启跟踪的时间为 1.73 s / 1.57 s。此计时供参考；只对该输入和环境测量。重现当前结果可运行 `python3 -B benchmark_influence.py`。[旧读数](evidence/influence-v1-benchmark.json) · [新读数](evidence/influence-v3-benchmark.json)

## 预登记实验

两种权重分别覆盖所有 243 个长度为五、取值为 {−2,0,3} 的响应序列。局部修补先对原区块内幸存站做加权单调拟合，再将其截到原相邻区块值之间，其他区块保持原拟合。完整对照允许所有区块变化。另用穷举连续分区的有理数最小二乘解逐项检查全部 9720 个完整删站后的预测和全部删除前的估计。H2 要求所有预测的局部误差不超过 1e-12。详细假设与三项来源在[登记设计](DESIGN.md)。

| 权重 | 删站数 | 局部误差超限 | 影响越过原区块 | 无幸存站变化 | 最高影响站集合变化的数据集 |
|---|---:|---:|---:|---:|---:|
| 1,1,1,1,1 | 1215 | 63 | 63 | 363 | 7 / 243 |
| 1,3,2,4,1 | 1215 | 104 | 104 | 376 | 16 / 243 |

**H2 被反驳。** 2430 次删站中有 167 次局部误差超过门槛，最大误差为 2；在 486 组数据中，有 23 组会因采用局部修补而改变最高影响站集合。最大传播距离为四档。这些是指定有限枚举集合的精确计数，不能解释为实际设备上的发生概率。[原始删除对照](evidence/influence/cases.csv) · [逐数据集最高影响站](evidence/influence/rankings.csv) · [汇总](evidence/influence/summary.json)

### 在主面板内直接复核最大误差

文献评审独立定位了一个达到主面板最大误差的原始数据集。五站响应为 [−2,−2,3,−2,0]，重复数为 [1,3,2,4,1]。运行 `python3 -B ledger.py influence panel-witness.csv --station 3`，会删除该站的四条读数。其余四站经完整重拟合为 [−2,−2,2,2]，局部修补为 [−2,−2,0,0]；末站跨越原区块受到影响。[输入](panel-witness.csv) · [复核结果](evidence/panel-witness.json)

## 方法与沿革

statsmodels 的个案删除诊断提供问题框架，scikit-learn 的 LeaveOneGroupOut 界定站内重复观测的整体移除，SciPy 的保序区块接口提供局部修补所需的区块概念。三份源码的实查版本见设计记录。实现、数据和精确分区检查均为自主编写；不需要安装以上三种库。

替换登记事件为 1122。原始传感器估计器比较保留为[辅助基线](BASELINE.md)，其研究与评审结果独立归档，未计入本项目删站验收。[删站工作记录](STAGES.md) · [原始设计](DESIGN-original.md) · [原始工作记录](STAGES-original.md)
