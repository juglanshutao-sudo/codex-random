# 独立科学评审 A · Torsion Table

## V1 · 2026-12-03

评审人 science_a。版本 `da7fa96433d707cdf5a793b7d5309c0334a7e4b5`。本角色通过原三个限于登记形状与自由翘曲模型的判定。未发现导致 H1、H2 或 Q1 改判的证据。

**已有工作与贡献。** Green 等第 10 页式 (8)–(10) 同时给出奇数项级数、薄带式和带 0.63 系数的工程近似，图 3 已直接按宽厚比比较三者。原论文用 a 表短边，与本项目记号相反。Ike 表 1 的两个校准值确为 0.1406 和 0.2287，Oasys 也将窄矩形近似及圆形截面与极矩的等价分开处理。这里可归于本项目的工作是将误差阈值、转角、完整截面场、独立离散误差连为可重跑的定量实验。对其他批次 1,828 份本地登记按 Prandtl、Saint-Venant、矩形杆扭转和矩形截面扭转过滤，唯一命中的是一维浅水方程项目 sill-balance。[Green 等，第 10 页](https://proceedings.challengingglass.com/index.php/cgc/article/download/599/429/2028#page=10) · [Ike，表 1](https://www.iieta.org/download/file/fid/13949#page=6) · [Oasys GSA](https://docs.oasys-software.com/structural/gsa/version/10.2.7/references-theory/saint-venants-approximation/)

**独立操作与数据。** 从仓库根运行 `git archive da7fa96433d707cdf5a793b7d5309c0334a7e4b5:torsion-table--5fb1bc7f--p01 | tar -x -C "$tmp"`，其中 tmp 为新建空目录。下列命令在解包目录执行。环境 Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0。

```sh
python cli.py solve examples/rectangle.json --out ../a-solve
python cli.py sweep --out ../a-sweep
python - <<'PY'
import math, numpy as np
from scipy.optimize import brentq
from torsion import series_J
n2=np.arange(1,1200,2,dtype=float)**2
for r in (1.,2.):
    beta=256/math.pi**6*np.sum(1/(n2[:,None]*n2*(n2[:,None]/r**2+n2)))
    print(r,beta)
def err(r):
    j=series_J(r,1,1024)[0]
    return r/(3*j)-1,3*j/r-1,r*(1-.63/r)/(3*j)-1
for r in (1,2,10,12.8,16,20):
    print(r,err(r))
print(brentq(lambda r: err(r)[0]-.05,10,20),brentq(lambda r: err(r)[1]+.05,10,20))
PY
```

示例 J=4573.6335 mm⁴、θ=0.0084094054 rad。扫出 192 条方法记录，H1/H2/Q1 均无例外。上例用双正弦展开独立复算 β，正方形 0.140577014892，2∶1 为 0.228681676961，均与发表表格的舍入一致。只用 1024 个奇项的连续级数再对照，r=12.8 时薄带 J 偏高 5.178815%，在定扭矩下转角幅值偏低 4.923819%。两条 5% 门槛分别为 13.235226402 和 12.604977526。源代码 `torsion.analyze` 的两个比率与此一致，当前 `cli.run_sweep` 只定位 J 的阈值，README 已注明该归属。

**后续可验收的能力。** 用户关注的刚度与转角在 12.8∶1 给出相反的 5% 合格决定。建议让扫参直接按观测量给出两个阈值、区间和反例，并与 Green 式 (10) 的工程替代同表比较。作为验收，12.8∶1 应区分两种决定，2∶1 时式 (10) 的 J 有符号误差约 −0.1523%，方形约 −12.2664%。原 H1/H2/Q1 应留在原协议下。截面结果可用于均匀各向同性实心长杆的圣维南扭转；夹持端的翘曲约束需要其他边值问题或实测证据。

## V3 最终复验 · 2026-12-03

**判定通过。** 复验指纹 `8f565fb5fa9028ab486bea2c2fe9b12326919980`。V1 提出的分观测量判断、文献近似及分段误差区间已能由公开入口取得。单独解包 `git archive 8f565fb5fa9028ab486bea2c2fe9b12326919980:torsion-table--5fb1bc7f--p01`，在该副本用 Python 3.12.14 执行：

```sh
python cli.py solve examples/split-decision.json --out ../split
python cli.py sweep --out ../a5
python cli.py sweep --out ../a002 --tolerance-pct .002
cmp ../a5/raw.csv results/v1/raw.csv
cmp ../a5/summary.json results/v1/summary.json
```

在 12.8∶1 的导出中，薄带 J 偏差 +5.17881483% 超限，转角 −4.92381935% 合格。两个 5% 门槛分别为 13.235226402、12.604977526。文献式 (10) 的方形及 2∶1 偏差为 −12.26635921%、−0.15232693%。查原文第 10 页，Green 等把式 (10) 标为 AS 1288 的版本，技术上可全称为“Green 等文献式 (10) 所列 AS 1288 近似”。界面与字段的简写指向可核查的式号。[Green 等原文，第 10 页](https://proceedings.challengingglass.com/index.php/cgc/article/download/599/429/2028#page=10)

我独立把级数改写为 ζ(5) 奇项常数减去快速衰减项，以 scipy.special.zeta 和 scipy.optimize.brentq 复算。两种容差合计 10 个交点均落入导出的数值夹界。0.002% 下式 (10) 的 J 三个交点为 2.665469336、2.773901195、13.074063070，转角为 2.665470212、2.773902563、13.073814193。按 J，r=3 超限而 r=2.7 与 r=16 合格，实证说明必须保留离开的交点。两条 cmp 均成功，预注册仍独立。供用户核查的边界仍是 1≤r≤32 和自由翘曲均匀实心杆，严容差衡量理论近似误差。
