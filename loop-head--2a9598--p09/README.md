# Loop Head · 闭环水头

> V3 交付记录 · [独立复验与冻结源码](../_lab/batches/20261202-2a9598eba2c8/acceptance/P09.md) · [批次展页](../_lab/batches/20261202-2a9598eba2c8/index.html)

给排水课堂中的一个分流问题：同一水库经两条支路向下游送 9 L/s，学生把其中一根管的箭头画反。沿箭头计算的流量应当是多少，绕环相加的压降能否回到零？编辑一份 JSON，命令行给出每个节点水头、每根管的有符号流量，以及可以逐项相加的残差。所有示例都是专为教学编制的合成管网。

## 第一次实验

在项目目录用 Python 3.9 或更高版本运行，全部依赖来自标准库。实际验证环境为 Linux、CPython 3.12.14。

```sh
python3 loop_head.py examples/fork.json --json fork.result.json
```

结果应为 R 100 m、A 和 B 均 64 m、T 28 m。支路 R–A–T 送 6 L/s，R–B–T 送 3 L/s。TB 定义为 T → B，因此流量为 −3 L/s，其阻力压降为 −36 m。绕一圈有两个 +36 和两个 −36 m。终端显示便于读数的精度，导出的 JSON 保存浮点计算值。可直接查看[终端实录](evidence/fork.session.txt)和[对应结果](evidence/fork.result.json)。

复制 `examples/fork.json`，把 RB、TB 的 r 都改成 1，重新运行。预测各支路 4.5 L/s，下游水头 59.5 m。再把 T 的 demand 改成 −9，T 会注水，所有方向翻转。边的箭头给出记号正方向，双向管段允许逆流。

## 建一个算例

| 位置 | 字段 | 解释 |
|---|---|---|
| nodes 数组 | id 与 head | 固定水头，单位 m。可作为源或汇，供水量由解确定 |
| nodes 数组 | id 与 demand | 净取水，单位 L/s；正数取水、负数注水、0 表示无外部交换 |
| edges 数组 | id、from、to、r | 已登记且不同的两端点。r 单位 m/(L/s)² |
| 顶层 | title（可省略） | 算例名称 |

同一节点恰选一个边界字段。节点与管段各自在所属数组内使用唯一的字符串 ID。支持平行管、孤立节点、多个固定水头和多分量。按完整模型检查输入；限定 1–64 个节点，最多 96 条边，1e−8 ≤ r ≤ 1e8，水头/需求绝对值 ≤ 1e8。数值是否达到输出容差，要看实际残差。

```sh
python3 loop_head.py examples/bridge.json
python3 loop_head.py examples/islands.json --json islands.result.json
python3 -m unittest -v
```

桥网解析解为两支路分别送 2 L/s，中间桥管 UL 为零。在残差容差下其浮点解可能带约 1e−10 L/s 的尾数。`islands` 展示三个分量：R–J 可求绝对水头；U–V 总需求为零，只求相对水头（U = 0 m，V = −18 m）；孤点 X 净取水 1 L/s，无外部源，质量守恒无解。退出码 0 表示所有分量取得合格绝对解，2 表示至少一个分量相对、无解或未通过数值验收，1 表示模型读取、校验或导出失败。

## 计算与验算

每根管服从 H_from − H_to = r Q |Q|。先建生成树，从参考点沿路径分配各节点需求。对每条非树边构造一个基本环，向全环叠加同一循环流量可保持各节点连续性。多个定水头之间再加入路径未知流量，约束该路径累计阻力压降等于两端给定水头差。逐环与逐路径以二分法求单调标量方程的根。每项能量方程同时以绝对门槛和该路径压降量级的相对门槛判断收敛；极小流量在平方前缩放，最多 400 轮。沿树积分阻力损失恢复水头。

导出的每个分量给出节点净流入、取水量、质量误差和定水头点的源供水量（正数表示向子网供水）。每根边保存流量、阻力压降和两端水头差对该压降的误差。每个基本环逐段列出 `sign` 和 `drop_m`，从管阻与流量重算环路能量；直接对节点水头差绕环求和会望远镜抵消，无法检出不满足能量方程的流量。验收同时检查固定水头误差、环路能量、边本构与节点连续性，绝对容差分别为 1e−8 m 和 1e−9 L/s。平衡浮置分量的参考水头为显示用零点。无解和迭代未通过残差门槛分别标记。

### 可复现实证

```sh
python3 v0.py
python3 -m unittest -v
python3 loop_head.py examples/fork.json --json fork.result.json
```

V0 的独立两路线标量试验按串联总阻力 2 和 8 求根，并与解析式比较，[原始数值在此](evidence/v0.txt)。V1 用同一模型走通 JSON → 求解 → 终端 / JSON。8 组测试包含 7 节点、11 边、2 定水头的制造解：预设一组水头，直接从水头差反推每管流量与节点需求，再只以需求和边界重建两套量。另有反向、平行管、零桥接、断网、非法输入与主动篡改流量后审计失败的用例。[测试输出](evidence/v1-tests.txt)

## 对两次作业逐项验算

为比较改阻前后的流量分配，在 `fork-equal.json` 中已把 RB 和 TB 的阻力从 4 改为 1。依次运行以下四条命令。第一和第二条分别从模型求解，后两条只读取已经保存的模型与结果。

```sh
python3 loop_head.py examples/fork.json --json fork.result.json
python3 loop_head.py examples/fork-equal.json --json equal.result.json
python3 check_result.py examples/fork.json fork.result.json --json audit.json
python3 compare.py examples/fork.json fork.result.json examples/fork-equal.json equal.result.json
```

两条支路现在均为 4.5 L/s。TB 从 −3 变为 −4.5 L/s；按图上箭头的差是 −1.5 L/s，沿实际 B → T 的输送量增加 1.5 L/s。出口 T 水头从 28 m 升至 59.5 m。比较器按 ID 配对，允许输入行重新排序，要求两份绝对解均通过核验并拥有相同的节点和有向管段。[完整逐项差值](evidence/comparison.txt)

验算器重读原模型和导出的 `head_m`、`flow_L_s`。它独立遍历拓扑、选择生成树、从每条非树边重建基本环，用十进制有理数重算连续性、管阻、固定水头和环路能量，并检查节点/边覆盖、方向、分量划分、状态及相对基准。验算对象是主水头与流量表，存档中的附属残差栏可用新导出的 `audit.json` 重新生成；两个档案中的环编号可随生成树选择变化。通过核验返回 0，方程或状态失配返回 2，文件或结构无效返回 1。无解分量的正确诊断也可通过核验。[原算例独立重开表](evidence/reopened.json)

```sh
python3 check_result.py examples/fork.json examples/fork-tampered.result.json
```

这份故障样本只改 TB 的带符号流量，从 −3 改为 −2.5 L/s，保留原有通过标志。验算器给出 TB 压降误差 −11 m、B 多流入 0.5 L/s、T 少流入 0.5 L/s，以及 `+RA +AT +TB -RB` 的残差 +11 m。学生能由这些行从错误的环追查到具体管段。[故障定位实录](evidence/tampered-check.txt)

## 数值范围与版本记录

输入 JSON 的小数/科学记数词元允许至多 1024 个字符。非零输入小到 binary64 会变成零时，或指数大到十进制解析器无法表示时，CLI 返回 1。无锚区的总取水通过十进制词元的精确和判定。两个可表示需求相减仍可能小于 binary64 下限，无解分量此时同时导出 `total_demand_exact_L_s` 字符串。例如 1.0000000000000001e−323 加 −1e−323 会保留非零差 1E−339。水头和流量本身使用 binary64；绝对残差门槛决定报告精度，微小压降可以低于显示分辨率。例：水库水头 1 m、流量 1e8 L/s、阻力 1e8 时，落盘水头舍入会产生 1 m 残差，状态为 `unconverged`，不会认作无解或合格解。

| 阶段 | 问题、改动和验收 |
|---|---|
| V0 | 单环分流是否与解析式相符。两条路径流量为 6、3 L/s，通过 1e−10 L/s 门槛。|
| V1 | 完成离线输入、导出、基本环与多边界求解，8 组作者测试通过。独立评审在冻结版本 `8c12301` 用原始十进制词元触发了两例相反的无锚分类错误。[评审记录](../_lab/batches/20261202-2a9598eba2c8/reviews/method/P09.md) |
| V2 | `083ae04` 引入十进制词元和精确需求和。随后扩展极端指数、精确边阻下界与极小非零和的回归，原评审的两类词元分别得到 relative、infeasible。Linux / CPython 3.12.14 下 11 组测试通过。[原反例](evidence/v2-decimal.txt) · [边界回归](evidence/v2-tests.txt) |
| V3 | 新增重开验算、双版本课堂比较、独立建环及篡改样本。针对小流量和大水头相消加入缩放、相对收敛条件及针对导出数值的精确残差。18 组测试通过，包括压差 1e−10 m 仍恢复 0.1 L/s、需求 9e−220 时仍按 2∶1 分流。附源码和算例清单供复验。[测试记录](evidence/v3-tests.txt) · [版本清单](evidence/v3.sha256) |

### 需求依据及参照

| 参照 | 对应用户操作及实现差别 |
|---|---|
| [EPANET 网络模型](https://epanet-manual.readthedocs.io/en/latest/3_network_model.html) | 课堂沿用固定水库水头、正负需求和管段三类输入。EPANET 同时描述泵、阀和水质等设备与过程，本文把题目收敛于稳态被动管路。 |
| [EPANET 水力算法 §13.1](https://epanet-manual.readthedocs.io/en/latest/analysis_algorithms.html) | 官方以节点连续及管段阻力关系联立求解，梯度法更新水头。本项目改用保持连续性的环流与边界路径校正，保留每个基本环的有符号求和项以便手算。 |
| [WNTR 结果对象](https://usepa.github.io/WNTR/resultsobject.html) | WNTR 按节点或边索引不同时刻的 head 和 flowrate，便于后处理。此处同样保留实体 ID，以单次 JSON 保存一个稳态解及分量级审计，离线运行不需要 pandas。 |
| [Hardy Cross 1936 年原文](https://www.ideals.illinois.edu/items/4876/bitstreams/19082/data.pdf) | 从初始守恒分配开始逐环修正是经典教学思路。这里为每根环路方向求一维精确至浮点精度的校正量，并扩展到多定水头路径。 |

这些依据说明建模者需要节点和管段结果。教师是否会用本工具布置作业尚未经过用户访谈。课堂假定恒定需求与恒定二次阻力，仅给总水头；压力还需要标高等信息。输出没有经过现场标定，不涵盖泵阀、水锤、时变、管径选型或实际市政设计。
