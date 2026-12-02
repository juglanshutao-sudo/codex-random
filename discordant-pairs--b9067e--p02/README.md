# 相同净变化的两张配对表

七个对象各测两次。第一次有一个阳性，第二次有六个阳性。仅凭两次的总数，能否判断结果显著？在 5% 阈值下，答案取决于原先阳性的那个对象后来怎样。

| 原先阳性的对象 | 转阳 b | 转阴 c | 双侧精确 p | 双侧 mid-p | mid-p 决定 |
|---|---:|---:|---:|---:|---|
| 仍为阳性 | 5 | 0 | 0.06250 | 0.03125 | 拒绝 |
| 转为阴性 | 6 | 1 | 0.12500 | 0.07031 | 保留 |

两行是刻意构造的最小见证。对全部更小的样本穷举，任何相同前后边际的两张表都无法改变 mid-p 的决定。精确法要到八个对象才有这种现象，前后阳性数分别为 1 和 7。表内“保留”表示未拒绝边际概率相等的零假设。比较配对模型上线前后的通过情况时，只保存两次通过总数会丢失这种区别。

## 运行

在本目录运行。主要命令只用 Python 3.9+ 标准库，输出一行一个 JSON。每个 p 值和拒绝率提供小数与精确分数。命令行参数既可用小数，也可用分数表示概率。

```sh
python3 mcnemar.py table 12 7 1 1
python3 mcnemar.py margins 7 1 6 --alpha .05
python3 mcnemar.py witness --max-n 20
python3 mcnemar.py sweep --d-min 5 --d-max 16 --q .5 .8
python3 experiment.py --out demo
python3 v0.py
python3 verify.py
```

表格行依次是前测 0、1，列依次是后测 0、1。第四个参数是两次皆为 1 的人数。第一个命令重算 Bentur 数据，在 21 人中有 7 人转阳、1 人转阴，精确 p 为 9/128，mid-p 为 5/128，与论文表 6 的四位小数相符。数据只以归总形式使用。[已发表表格的输出](demo/published-table.json) · [论文表 1 和表 6](https://pmc.ncbi.nlm.nih.gov/articles/PMC3716987/)

`margins N BEFORE AFTER` 输出与这两个边际相容的每张表，按翻转数递增排列。`witness` 按 N 从小到大枚举所有净增加的边际组合。净减少的情形可交换前后得到，净变化为零时两种检验按本项目的约定恒得 p=1。若预算内找不到见证，输出已检查至哪个 N 和已找到的检验。一次输入表最多 512 个不一致对，固定边际枚举限 N≤512，扫参限 d≤256，最小见证搜索限 N≤40。负计数、空表、越界边际或不合法的概率会返回状态码 2 并解释错误。

## 实验与结果

设 d=b+c 为翻转总数，q 为一次翻转属于 0→1 的概率。假定不同对象的翻转方向相互独立、共享同一 q。在固定 d 时，b 服从 Bin(d,q)。零假设取 q=1/2。检验规则为 p≤α 时拒绝。不拒绝区间取闭区间，区间外两尾均拒绝。d=0 表示未观察到方向信息，两个 p 记为 1。

令 k=min(b,c)，L=P(B<k)，w=P(B=k)，其中 B 服从 Bin(d,1/2)。双侧精确为 min(1,2(L+w))，本实验预先指定的 mid-p 为 2L+w。偶数 d 的中心格给出 1。Fagerland 等的公式 (6) 对中心格采用 1−w/2，非中心格与本实现相同。这一区别不会改变本实验三档 α 的决定。在高阈值下使用本程序时须按上述中心约定解释。条件拒绝概率按拒绝区内的 Bin(d,q) 质量求和。q=1/2 给出条件大小，q≠1/2 给出条件功效。

| α | 条件大小最大的 d | mid-p 条件大小 | 精确法在同一 d 的大小 |
|---:|---:|---:|---:|
| 1% | 7 | 1.5625% | 0% |
| 5% | 16 | 7.6813% | 2.1271% |
| 10% | 12 | 14.5996% | 3.8574% |

这些最大值限定于预定 d=0…60。α=.05、d=16 时，精确法的不拒绝区间为 b=4…12，mid-p 为 b=5…11。q=.8 时相应功效为 59.81% 和 79.82%。功效增加伴随着该 d 下零假设拒绝率的增加。把各 d 混合需要另外给出 d 的分布。预注册设计、915 个网格点、每档的超额位置与全部最小见证均可复算。[预注册](evidence/preregistration.txt) · [完整网格](demo/grid.csv) · [越界位置](demo/extrema.json) · [最小见证](demo/witnesses.json)

![固定翻转数，比较零假设下的拒绝概率与方向倾向为 0.8 时的功效](demo/conditional-rates.png)

可选的绘图与外部对照依赖 Matplotlib 和 SciPy。推荐在虚拟环境运行下列命令。图按实测格点连线，横轴取整数。输出完全确定，无随机种子。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install matplotlib scipy
python experiment.py --out demo --plot
python verify.py --scipy
```

## 参照与来源

2026-12-02 查阅了以下原文或官方 API 页面。项目的需求判断来自论文配对表案例及“只有边际统计”这一构造场景，未收集用户访谈。

- Fagerland、Lydersen、Laake（2013）给出两种检验、已发表配对表和完全枚举结果。这里沿用非中心的 p 值计算，并以其 Bentur 表核对接口。本文固定 d，原文对固定 N 的配对模型计算总体拒绝率。原文的特殊中心约定见上文。数据示例依据表 1 重排行列。原文按 CC BY 2.0 发布。[论文](https://doi.org/10.1186/1471-2288-13-91) · [许可](https://creativecommons.org/licenses/by/2.0/)
- statsmodels 的 mcnemar 接收完整的 2×2 表，可选精确二项与渐近卡方。这里沿用以两格不一致数为核心的输入，增加同边际见证搜索。本项目只比较精确与 mid-p。[官方接口](https://www.statsmodels.org/stable/generated/statsmodels.stats.contingency_tables.mcnemar.html)
- SciPy 的 binomtest 接收成功次数、试验次数、零假设概率和备择方向。外部核验逐格调用其双侧接口，对正 d 的 1,890 组精确 p 值进行数值比对。本实现只处理配对方向零假设 q=.5，不提供通用二项区间。[官方接口](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.binomtest.html)

批次历史参照包括 20261201-heliograph-4e0021-P01 的单组二项区间覆盖和 20261201-88bbedb1-P02 的投票直方图枚举。两者从既定的一组计数出发。本项目将丢失的配对对应关系作为变量，在相同边际下寻找决定翻转的最小样本量。除标明来源的汇总表外，参数、互为反例的表、计算与图均为本项目生成。原创代码与图按 [MIT](LICENSE) 许可。

[阶段记录与审查](evidence/stages.md) · [验证输出](evidence/verification-v1.txt)
