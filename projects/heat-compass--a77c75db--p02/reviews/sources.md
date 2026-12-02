# P02 热场罗盘独立研究评审

受审 SHA `24d3793c3affd901839f9562e5f8dbc12ca9acc5`。热场误差阶与文献归属。独立研究评审甲 `/root/research_sources`，未参与实现。2026-12-01 UTC，Linux x86_64 (glibc 2.41)，Python 3.12.14、NumPy 2.3.5、Matplotlib 3.10.8。命令在只读快照 `/workspace/lab-review2/projects/heat-compass--a77c75db--p02` 中执行，以 `git rev-parse HEAD` 确认上述完整 SHA。

**判断：数值通过，已有工作归属与预设出处需修订。** 所有三层误差和等波长实验末层的阶数都符合公布的区间。混合的两种波向恢复二阶，均值守恒与棋盘模增长可以同时发生。结论限于所选的固定可分辨模、均匀周期方格和相同终时；等终时精度不提供程序耗时排名。原书中的二维 Fourier 放大因子、谱方法章节的周期 DFT 背景和 Driscoll–Braun 的逐特征值绝对稳定性均能对上对应表述。SIAM 一项核对到章摘要。[Linge 与 Langtangen 的二维扩散分析](https://hplgit.github.io/fdm-book/doc/pub/book/html/._fdm-book-solarized012.html) · [Trefethen 第 3 章](https://epubs.siam.org/doi/10.1137/1.9780898719598.ch3) · [Driscoll 与 Braun](https://fncbook.com/absstab-diffusion/)

**需修订的研究定位。** Kevin T. Chu 的直接相关论文明确列举了一维前向 Euler 取 Δt=Δx²/(6D) 的已知四阶提升，预印本 §4.3 又分析二维五点的混合导数余项及九点修正。项目内的轴向模精确退化到该一维问题。验收建议为引用该原始工作，将可复现贡献具体界定为保持五点、按给定 Fourier 方向调谐、同波长旋转和两模叠加。保留三本教材作基础。[Chu 期刊版](https://doi.org/10.1016/j.amc.2011.08.108) · [预印本全文](https://arxiv.org/pdf/0811.2847)

**阈值的发布证据。** 工作区批前 `/workspace/preflight/P02/research.md` 写有 3.8–4.2、1.8–2.2、末两层估阶和有限标量预探查。版本 937eae9 在项目目录只归档标量代码与 V0 数据，当前项目 README 随 6d0077e 才入库。当前观测支持假设；若要让独立克隆者核实“事先”及 V0 已经算过相同方向，验收时应把原始预检文本附到项目中，说明来源、归档时间与已有标量结果，提供可验证的早期记录（如有）。文中在预检中已经见到的四阶现象应描述为解析预言的数组实现复验。

## 运行证据

```sh
python -B verify.py results
```

```text
PASS: 108 matched Fourier references, 8 rotation cases, 1458 signed stability records
```

下列核查直接读取受审数据，命令与实际标准输出完整保留。

```sh
python -B - <<'PY'
import csv,math
from fractions import Fraction
def check(file):
    rows=list(csv.DictReader(open("results/"+file+".csv"))); errors={}; worst=0.
    for r in rows:
        k=(r["field"],r["method"],r["ratio"]); n=int(r["n"]); e=float(r["relative_rms"]); errors[k,n]=e
        if r["order"]:
            calc=math.log2(errors[k,n//2]/e); worst=max(worst,abs(calc-float(r["order"])))
            if r["method"]=="fd-forward" and n in (96,240):
                print(r["field"],Fraction(r["ratio"]).limit_denominator(10000),format(calc,".5f"))
    print(file,"rows",len(rows),"max order-column error",worst)
check("convergence"); check("equal_radius")
PY
```

```text
axis 1/24 2.00027
diagonal 1/24 2.00114
mixed 1/24 2.00041
axis 1/12 2.00098
diagonal 1/12 4.00166
mixed 1/12 2.00098
axis 1/6 4.00166
diagonal 1/6 2.00205
mixed 1/6 2.00205
convergence rows 108 max order-column error 0.0
5,0 1/6 4.00665
5,0 337/3750 2.00940
4,3 1/6 1.99959
4,3 337/3750 4.00347
equal_radius rows 8 max order-column error 0.0
```

## 修订后的独立复验

复验 SHA `2fda9ab479b96b1b97dca4c03ba0ac5eeaca47dd`。审者仍为 `/root/research_sources`，环境同首评。以下从 Git 对象导出本项目独立再跑，README 与 project.json 是两个受审 SHA 之间本项目的全部变更。

**文献归属已修，数值通过；附带原始预检的事项待办。** README 将轴向抵消归于已有工作，明确二维方向与混合对照是项目贡献。新提交导出的验收器再次通过全部主实验、旋转及边界记录。修订树仍只有后期 README 声明数值阈值和早期 V0 程序与结果；报告正文中的原始预检文本仍在独立克隆之外。可附原文并如实标记入库日期，或给出早期可溯源记录。此项只限制预设文本的公开时间证据。

```sh
review_dir=$(mktemp -d)
git -C /workspace/lab-batch archive 2fda9ab479b96b1b97dca4c03ba0ac5eeaca47dd projects/heat-compass--a77c75db--p02 | tar -x -C "$review_dir"
cd "$review_dir/projects/heat-compass--a77c75db--p02" || exit 1
export PYTHONDONTWRITEBYTECODE=1
export MPLCONFIGDIR="$review_dir/mpl"
git -C /workspace/lab-batch diff --name-only 24d3793c3affd901839f9562e5f8dbc12ca9acc5 2fda9ab479b96b1b97dca4c03ba0ac5eeaca47dd -- projects/heat-compass--a77c75db--p02
python -B verify.py results
rg -o '轴向抵消应作为已有数值分析结果的复核|https://arxiv.org/abs/0811.2847' README.md
git -C /workspace/lab-batch ls-tree -r --name-only 2fda9ab479b96b1b97dca4c03ba0ac5eeaca47dd -- projects/heat-compass--a77c75db--p02 | rg '预检|RESEARCH|PREREGISTRATION' || true
```

```text
projects/heat-compass--a77c75db--p02/README.md
projects/heat-compass--a77c75db--p02/project.json
PASS: 108 matched Fourier references, 8 rotation cases, 1458 signed stability records
轴向抵消应作为已有数值分析结果的复核
https://arxiv.org/abs/0811.2847
```

## 原始预检归档复验

**通过，来源与时序说明已修。** 最后复验 SHA `aadfa7b11dd8d28982f952a9240687760b010626`。独立研究评审甲 `/root/research_sources` 在同一环境中逐字节核对原始工作区笔记与此次归档。二者 SHA-256 相同。ITERATIONS.md 准确区分了 Git 中先于数组试验的标量程序、结果，以及后来才纳入 Git 的详细接受窗。这个公开记录已能支持读者核对原始内容与已知顺序。详细接受窗的早期独立时间戳仍不可追溯，作者已经据实披露，研究验收无剩余阻断项。原始引文补充期刊 DOI，修订版验收器对主实验及等波长实验的相邻阶数执行复算。运行输出如下。

```sh
review_dir=$(mktemp -d)
git -C /workspace/lab-batch archive aadfa7b11dd8d28982f952a9240687760b010626 projects/heat-compass--a77c75db--p02 | tar -x -C "$review_dir"
cd "$review_dir/projects/heat-compass--a77c75db--p02" || exit 1
sha256sum results/preflight.md /workspace/preflight/P02/research.md
rg -n '归档|时间戳|第三方|时序' README.md ITERATIONS.md
python -B verify.py results
python -B -m unittest -q
```

```text
a0ca197224ef70593aa6a0bed8fe746fed92265675a824d967f165248033b3e9  results/preflight.md
a0ca197224ef70593aa6a0bed8fe746fed92265675a824d967f165248033b3e9  /workspace/preflight/P02/research.md
ITERATIONS.md:11:### 预检记录的归档时间
ITERATIONS.md:13:负责人在选题预研时保存了方向交换、四阶/二阶接受窗与标量预测的原始笔记。为便于读者核对现将本地原文件归档到 [preflight.md](../results/preflight.md)。Git 中可独立核实 937eae9 的标量程序与结果早于 7f59b56 的二维数组实验。含完整接受窗的这份文字在主实验后才加入 Git，无法从 Git 历史单独证明文字的预先冻结时刻。独立复验以实际数组、解析误差和方向互换为依据。
README.md:28:`study` 在指定目录生成三组 CSV 和 PNG，同名结果将被更新。现成的 [逐条件收敛数据](../results/convergence.csv)、[等波长旋转数据](../results/equal_radius.csv) 和 [含符号的逐步稳定性时序](../results/stability.csv) 可直接导入表格工具。`verify.py` 只用标准库，以解析放大因子独立复算全部主实验和稳定性观测，同时检查方向对照、数据覆盖与质量漂移。
PASS: 108 matched Fourier references, 8 rotation cases, 1458 signed stability records
----------------------------------------------------------------------
Ran 8 tests in 0.097s

OK
```
