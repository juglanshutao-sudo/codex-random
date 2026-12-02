# P01 独立评审 A · 研究问题、既有研究及归因

评审任务 `/root/research_questions`。我未参与方案设计、编码或证据生成，亦未修改项目。本次审核提交为 `5b0fd8ee1cd4b0c0848c7813190971ff5cb65fe4`，逐文件计算 Git blob 标识，对照该提交树后在副本运行。数据为该提交的 `results/raw.csv.gz` 与 `replicates.csv`。环境为 Linux x86_64、CPython 3.12.14、NumPy 2.3.5，独立求解使用 SciPy 1.17.0。

**核对研究依据。** Turnbull 的问题包含分组、删失与截断，本项目仅处理有限区间 (L,R]。Fay 与 Shaw 的第 2.1、2.2 节支持区分非信息性巡检、质量的识别和单元内部 CDF 的表示不唯一。固定质量的点态上下界有明确含义，抽样置信度没有包含在其中。日本计量生物学会论文报告了部分删失条件下中点替代的较低均方误差，足以支持采用中点作竞争基线，项目改用积分绝对误差并另行实测。[Turnbull](https://doi.org/10.1111/j.2517-6161.1976.tb01597.x) · [Fay 与 Shaw](https://cran.r-project.org/web/packages/interval/vignettes/intervalCensoring.pdf) · [中点替代原始研究](https://doi.org/10.5691/jjb.24.71)

**复算。** 项目目录执行 `python -B accept.py`，结果为 `Verified 23040 raw observations, 240 paired fits, 6 groups.`。独立由原始区间构造容纳矩阵 A 和频重 w，在非负单纯形用 SciPy SLSQP 最小化 −Σwᵢlog(Ap)ᵢ，解析梯度为 −Aᵀ(w/(Ap))，ftol=1e−12，再在 2,400 个中点重积分。两个独立错峰组各 40 次均求解成功。递增寿命的均值配对差为 +0.003603，MCSE 0.000843，中点胜 29 次。递减寿命为 +0.002581，MCSE 0.000906，中点胜 27 次。与发布的 240 格点结果同向。重算未剔除 EM 超限的两项。四设备样本的似然为 p²(1−p)，p=2/3，1.5 天的可取范围确为 [0,2/3]。

**需处理 A1。** 从相位 0 的日程转为离散随机相位，同时改变了每个设备的计划巡检次数。包括两个端点时，相位 0 有五次，另外三种相位各有六次。读取原始记录发现，同步组 3,840 台均为五次，独立错峰组中 2,849/3,840 台为六次，均值 5.741927。分配更多巡检与错开时点在此对照中同时发生。H1 的日程整体比较成立，如解释为等巡检预算下的独立错峰效应，需另设等次数对照。信息性组改变了相位边际分布，此点作者已经注明。

在项目目录可直接复核 A1：

```sh
python -B - <<'PY'
import csv, gzip
from collections import defaultdict
counts = defaultdict(list)
with gzip.open("results/raw.csv.gz", "rt") as f:
    for row in csv.DictReader(f):
        if row["law"] == "increasing":
            counts[row["schedule"]].append(5 + (float(row["offset"]) != 0))
for name, visits in counts.items():
    print(name, len(visits), visits.count(6), sum(visits) / len(visits))
PY
```

独立判定为 H2 负结果有复算支持，H1 的日程比较数值成立，A1 待作者对归因范围作出回应。两种合成寿命与固定相位集合限定了外推范围。

## 最终复验 · 通过

评审 A 于最终提交 `c221391cc7c2576ad7c3f058ed5466ced2765308` 复验。四项目相关文件与提交树比对无差异。环境同上。执行 `python -B validate.py` 的七项测试通过，其中包含两相邻浮点端点的 CLI 与极端值中点。执行 `python -B accept.py --sensitivity` 复建 23,040 条观测、240 个主拟合、480 个敏感性拟合、12 个敏感性分组及两项约束重拟合。

另以 csv.DictReader 独立遍历 `results/sensitivity-replicates.csv`，按 law 和 calendar 分组取 40 次均值。五次早移、晚移日历对同一人均计划五次，原独立组均为 5.741927 次。按“早移、晚移”排列，递增寿命的配对误差差为 −0.019131 和 +0.001398，递减为 −0.000663 和 −0.017935。四个等次数组的包络均宽 0.072135 至 0.144537，低于同步组 0.25。检查相位置换前后计划次数相同，递增/递减组的 Turnbull 误差从 0.093166/0.106314 变为 0.037679/0.037453。README 已区分原比较与事后敏感性，协议写明计划次数与真实提前停检的差别。A1 已关闭，反例及负结果均保留。
