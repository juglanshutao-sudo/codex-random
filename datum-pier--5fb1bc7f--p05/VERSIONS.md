# 开发与复现记录

## V0 · 机制验证

按冻结的 [验收假设](evidence/v0-plan.md)，先以毫米整数手算标石差、出版表差、往返及人为 20 毫米错抄。两枚标石推出 1594 与 1595 毫米，扰动后残差 −21 毫米。可独立运行 python3 -B evidence/v0.py，比对 [原始结果](evidence/v0-run.txt)。遗留工作是使站期和单位匹配、输出归档及重开经过真实文件入口。

## V1 · 可审基线

完成原始 HTML、MDAPI 基准表读取，标石 CSV 行级核对、多个观测的有向转换、保守舍入界及自包含 JSON 报告。测试使用 V0 的整数结论复核十进制实现，穷举两张示例表的全部可选基准对并逐对回算。

| 运行命令 | 检查结果 |
| --- | --- |
| python3 -B pier.py audit examples/observed.json --save evidence/observed-report.json | [11 石核对，真实水位 0.518 → −1.077 米](evidence/v1-observed.txt) |
| python3 -B pier.py reopen evidence/observed-report.json | [从内嵌材料重算](evidence/v1-reopen.txt) |
| python3 -B pier.py audit examples/mdapi.json | [站点零面路径，11 石相容](evidence/v1-mdapi.txt) |
| python3 -B pier.py audit examples/scope-errors.json | [三条带原因的拒绝](evidence/v1-refused.txt)，退出 2 |
| python3 -B -m unittest discover -s tests -v | [10 组检查](evidence/v1-tests.txt)，含临界舍入、伪造站号、未列 NAVD88、负数、损坏归档、同名导出保护及 CLI 退出码 |

运行系统为 Linux，Python 3.12.14。可用 sha256sum -c evidence/sources.sha256 验证本包四个来源文件。报告保存命令仅新建文件；复现时可以自行指定新的临时文件名。仍待独立评审，其他站的表头变体和尚无直接标石依据的基准对是进一步验证的范围。

## V2 · 同一基准对的共同区间

针对独立评审 F05-1，先在 V1 输入一正一反的两行合成标石。单石各自通过，整案错误退出 0。V2 对照同一张出版表，将差值统一方向后对所有区间取交集。相反方向的两行提供 1.595 m 下界和 1.593 m 上界，整案退出 2。测试另含接触端点、顺序反写、11 枚真实标石和旧版报告复开。[修前输出](evidence/v2/before.txt) · [修后输出](evidence/v2/after.txt) · [13 项测试](evidence/v2/tests.txt)

冻结的 [V2 源码](evidence/v2/pier.py) 可以直接以 python3 -B evidence/v2/pier.py audit examples/pair-conflict.json 调用。sha256sum -c evidence/v2/snapshot.sha256 校验当时源码及回归测试。测试快照使用与 tests/test_joint.py 相同的目录布局，单独复跑时把源码与测试复制到项目副本中的对应位置。V2 留有跨不同基准对的闭环差距。

## V3 · 多基准共同可行性

使用精确十进制的差分约束。先检查逐石及同对区间，再把同一出版表中各基准各自相对原点的范围和所有标石关系加入同一图。Bellman–Ford 的负环给出矛盾证据；可行时的最短路界定观测所请求偏移的可行端点。标石可声明逐行出版步长。

| 复现条件 | V2 与 V3 的变化 |
| --- | --- |
| 三对各自可行，三角形不能闭合 | V2 [给出两项换算](evidence/v3/before.txt)，V3 [列出三条有来源的边并拒绝](evidence/v3/after.txt)。三条上界之和为 −0.0009 m。 |
| 两行用 0.0001 m、另一行用 0.001 m | [不同精度回路](evidence/v3/mixed.txt) 的证据缺口为 0.0006 m。 |
| 三对可闭合，含反向输入 | [输出可行区间和换算](evidence/v3/feasible.txt)。测试另核对两条较精细的间接证据将 1.594 m 的范围收紧为 [1.5938,1.5942] m。 |
| 独立穷举交叉检验 | 以 0.0001 m 为整数单位，枚举 11³ 组参考面偏移。27 种三边扰动中有 7 种可行、20 种不可行，逐一核对判定与可行输出两端。合计 [17 项测试通过](evidence/v3/tests.txt)。 |
| 报告复开及真实材料 | [V2 旧报告按原版复核后以新版拒绝](evidence/v3/regraded-v2.txt)，[V3 拒绝报告原样重开](evidence/v3/reopened.txt)，[真实水位及 11 石重开](evidence/v3/observed-reopen.txt)。[MDAPI](evidence/v3/mdapi.txt) 与 [越界组](evidence/v3/refused.txt) 均按预期。 |

各回路和混合步长样例为合成反例，真实 NOAA 数据仍沿用 V1 的同一站和历元。多环同时冲突时提供一条可复核矛盾环，尚未做其他实站的大样本质量验证。V3 当前等候原评审复验。
