# P03 正反读数台独立研究评审

受审 SHA `24d3793c3affd901839f9562e5f8dbc12ca9acc5`。消漂阈值与曲率反例。独立研究评审甲 `/root/research_sources`，未参与实现。2026-12-01 UTC，Linux x86_64 (glibc 2.41)，Python 3.12.14、NumPy 2.3.5、Matplotlib 3.10.8。命令在只读快照 `/workspace/lab-review2/projects/drift-chopper--a77c75db--p03` 中执行，以 `git rev-parse HEAD` 确认上述完整 SHA。

**判断：预设实验通过，斜率决策的适用条件须修订。** 937eae9 的 PREREGISTRATION.md 早于成果。固定同一四点预算，标准误、均值及方差四倍门槛均可复算。时钟校正属于消除漂移干扰变量的线性最小方差估计，其方差意义依赖独立同方差噪声。Swanson 与 Schlamminger 的原文说明对称 ABBA 可消除线性零点漂移，并对交替 AB 的多项式消漂计算统计代价；OIML R 111-1 附录 C.4.1.1 明确建议保持称量间隔恒定。Keithley 的原文确有换向与三读数 delta 测量、短时线性热电势设定。OIML 的称量范例和厂商的三读数方法均提供动机，四点权重及偏差由当前模型验证。未采集物理仪表数据。[作者论文](https://arxiv.org/abs/1009.1894) · [OIML 附录 C](https://www.oiml.org/en/files/pdf_r/r111-1-e04.pdf) · [Keithley 白皮书](https://www.tek.com/en/documents/whitepaper/accurate-low-resistance-measurements-start-identifying-sources-error)

**可复现问题。** README 主表之后把“漂移斜率超过此线”写作校正收益大于方差代价的决策规则。0.343 µV/s 只适于给定时刻、σ=1 且 q=0。按其模型取 (0,1,2,4) 秒、a=1、q=−1/11、σ=1，等权线性与曲率偏差正好抵消，MSE 为 0.25。时间校正的 MSE 为 0.28309，给出相反选择。固定窗 1/√5 的分界也需要 q=0；其他 σ 随 σ 线性缩放。验收建议在两处显式限定条件，或给出一般式 MSE=σ²Σw²+(aΣwτ+qΣwτ²)²。将同窗扫描标成探索性深化可保留阈值清晰性。

## 运行证据

```sh
python -B exact_check.py && python -B -m unittest -q
```

```text
t = (0, 1, 2, 3) weights = 1/4, -1/4, -1/4, 1/4
linear moment = 0 quadratic moment = 1 variance factor = 1/4
t = (0, 1, 2, 4) weights = 21/68, -4/17, -9/34, 13/68
linear moment = 0 quadratic moment = 30/17 variance factor = 35/136
----------------------------------------------------------------------
Ran 10 tests in 0.039s

OK
```

下列核查直接读取受审数据，命令与实际标准输出完整保留。

```sh
python -B - <<'PY'
import csv, math
from fractions import Fraction as F
from drift import certificate,ABBA
rows=list(csv.DictReader(open("evidence/conditions.csv"))); z=[]
for r in rows:
    n=int(r["n"]); v=float(r["theory_var_uv2"]); d=abs(float(r["sample_bias_uv"])-float(r["theory_bias_uv"])); dv=abs(float(r["sample_var_uv2"])-v)
    if v:
        z.append((d/math.sqrt(v/n),dv/(v*math.sqrt(2/(n-1)))))
    else: assert max(d,dv)<1e-9
print("conditions",len(rows),"noisy rows",len(z),"max |z(mean)| and |z(var)|",*(format(x,".4f") for x in map(max, zip(*z))))
ws=tuple(map(F,(21,-16,-18,13))); ws=tuple(x/68 for x in ws)
t=(0,1,2,4); q=F(-1,11); a=1
for label,w in (("equal",tuple(F(s,4) for s in ABBA)),("clock",ws)):
    var=sum(x*x for x in w); bias=sum(x*(a*u+q*u*u) for x,u in zip(w,t))
    print(label,"bias",bias,"MSE",float(var+bias*bias))
sweep=list(csv.DictReader(open("evidence/timing-sweep.csv")))
print("sweep rows",len(sweep),"max variance formula residual",max(abs(float(r["clock_var_factor"])-(.25+float(r["shift_s"])**2/20)) for r in sweep))
PY
```

```text
conditions 27 noisy rows 15 max |z(mean)| and |z(var)| 1.8999 1.8824
equal bias 0 MSE 0.25
clock bias -30/187 MSE 0.2830900225914381
sweep rows 19 max variance formula residual 5.551115123125783e-17
```

## 修订后的独立复验

复验 SHA `2fda9ab479b96b1b97dca4c03ba0ac5eeaca47dd`。审者仍为 `/root/research_sources`，环境同首评。以下从 Git 对象导出本项目独立再跑，README 与 project.json 是两个受审 SHA 之间本项目的全部变更。

**通过。** 新文在迟到布局及固定观察窗两处分别明确 q=0、σ=1；加入原审曲率反例并解释任意曲率按偏差平方加方差比较。在修订快照中重算仍得到 0.25 与 0.2830900225914381 µV²。无阻断项。

```sh
review_dir=$(mktemp -d)
git -C /workspace/lab-batch archive 2fda9ab479b96b1b97dca4c03ba0ac5eeaca47dd projects/drift-chopper--a77c75db--p03 | tar -x -C "$review_dir"
cd "$review_dir/projects/drift-chopper--a77c75db--p03" || exit 1
export PYTHONDONTWRITEBYTECODE=1
export MPLCONFIGDIR="$review_dir/mpl"
git -C /workspace/lab-batch diff --name-only 24d3793c3affd901839f9562e5f8dbc12ca9acc5 2fda9ab479b96b1b97dca4c03ba0ac5eeaca47dd -- projects/drift-chopper--a77c75db--p03
python -B - <<'PY'
import csv, math
from fractions import Fraction as F
from drift import certificate,ABBA
rows=list(csv.DictReader(open("evidence/conditions.csv"))); z=[]
for r in rows:
    n=int(r["n"]); v=float(r["theory_var_uv2"]); d=abs(float(r["sample_bias_uv"])-float(r["theory_bias_uv"])); dv=abs(float(r["sample_var_uv2"])-v)
    if v:
        z.append((d/math.sqrt(v/n),dv/(v*math.sqrt(2/(n-1)))))
    else: assert max(d,dv)<1e-9
print("conditions",len(rows),"noisy rows",len(z),"max |z(mean)| and |z(var)|",*(format(x,".4f") for x in map(max, zip(*z))))
ws=tuple(map(F,(21,-16,-18,13))); ws=tuple(x/68 for x in ws)
t=(0,1,2,4); q=F(-1,11); a=1
for label,w in (("equal",tuple(F(s,4) for s in ABBA)),("clock",ws)):
    var=sum(x*x for x in w); bias=sum(x*(a*u+q*u*u) for x,u in zip(w,t))
    print(label,"bias",bias,"MSE",float(var+bias*bias))
sweep=list(csv.DictReader(open("evidence/timing-sweep.csv")))
print("sweep rows",len(sweep),"max variance formula residual",max(abs(float(r["clock_var_factor"])-(.25+float(r["shift_s"])**2/20)) for r in sweep))
PY
rg -o 'q=0|0.28309002' README.md
```

```text
projects/drift-chopper--a77c75db--p03/README.md
projects/drift-chopper--a77c75db--p03/project.json
conditions 27 noisy rows 15 max |z(mean)| and |z(var)| 1.8999 1.8824
equal bias 0 MSE 0.25
clock bias -30/187 MSE 0.2830900225914381
sweep rows 19 max variance formula residual 5.551115123125783e-17
q=0
q=0
0.28309002
q=0
```
