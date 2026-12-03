# 方法独立终审 · V3

独立方法评审 /root/research_methods，2026-12-03 UTC。实测提交 `6ab0998ce5c49115db50f317101864754b18dbaf`。从冻结项目树导出至 `/tmp/c42-method-final`，以下命令从对应项目副本运行。Linux x86_64，CPython 3.12.14。评审人未参与作品研发。 项目树 `8c8b647dba560071a8d874c67a7c89b31c416d60`，NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8。

**结论：初审病态几何问题已修复。预置的收敛实验、闭式分支和选网决策通过；新增的单位尺度反例仍需修正。**

## 已闭合与新增方法

```sh
export OPENBLAS_NUM_THREADS=1
python -B verify.py
python -B lab.py audit --out ../audit01
for f in ../audit01/*.csv; do cmp "$f" "evidence/boundaries/${f##*/}" || exit 1; done
python -B lab.py plan --family alternating --amplitude .5 --weight .5 --through-mode 8 --max-error-pct 1 --max-elements 96 --out ../plan01
```

10 项测试通过，三张审计 CSV 字节相同。32 个单模态求根对照最大相对差 9.3814e−13；1,836 项双单元有限端谱最大差 7.1743e−13。源码的三对角 K−λB 直接由节点长度构成，与稠密广义求解独立。内部两个分支之外的中心模式单独列出；平滑映射族约二阶，规则交替族约四阶，归因边界合理。选网从 10 到 28 枚举 10 个可行偶数，26 个时最差第 8 模态 1.192214%，28 个时降到 .850473%，逐模态回执有 8 行。

复验初审条件 `[0,.25,.5,.5+2**-k,.75,1]`（k=48、52），与先前 85 位参考使用同一输入。下面分别返回 2，指示量为 .75 和 12，均未创建输出目录：

```sh
python -c 'import json; from pathlib import Path; [Path(f"../k{k}.json").write_text(json.dumps([0,.25,.5,.5+2**-k,.75,1])) for k in (48,52)]'
for k in 48 52; do python -B lab.py spectrum --nodes "../k$k.json" --speed 1 --weights 0 --modes 1 --out "../k$k"; done
```

## 仍需修正的单位尺度边界

四个均匀单元的无量纲网格在两个输入中完全相同，c/L 均为 1。集中质量、第一模态理论离散频率为 4 sin(π/8)/π = 0.4872476792022163 Hz。

```sh
python -B lab.py spectrum --length 1 --speed 1 --elements 4 --weights 0 --modes 1 --out ../normal-units
python -B lab.py spectrum --length 1e162 --speed 1e162 --elements 4 --weights 0 --modes 1 --out ../large-units
```

V3 两次都成功返回。第一例输出 0.48724767920221645 Hz，第二例输出 0.5002964922605952 Hz，差约 +2.68%；后者甚至把误差相对连续频率 0.5 Hz 的符号改为正。其缩放残差是 .00688577。最终物理频率可用双精度表示；`string_modes.py:94` 实际求单位波速、有量纲 K、B 的本征值，微小的 λ 丢失有效位，再在第 99 行乘回波速。建议先在无量纲坐标上求解，最后乘 c/L；也可明确拒绝该尺度并保留正常单位的输出。验收应同时覆盖两例、保留初审近重合节点的拒绝行为。本缺陷不改变预置单位算例的结论。

## V4 当前结论 · 方法与实现通过

2026-12-03 UTC，独立复验提交 `015b7702cc80a990a088e11b5c7aac467adf7a88`，项目树 `ff7ed9d786f845c6b7c2286d7f1c229da381e2e9`。从 Git 树导出至 `/tmp/c42-method-v4`，沿用上述依赖环境。V3 的极端单位尺度反例已闭合。

```sh
export OPENBLAS_NUM_THREADS=1
python -B verify.py
for e in 0 162 -162 300 -300; do python -B lab.py spectrum --elements 4 --length "1e$e" --speed "1e$e" --weights 0,.5,1 --modes 1,2,3 --out "../u$e"; done
python -B lab.py audit --out ../audit01
python -B lab.py study --out ../study01
python -B lab.py plan --family alternating --amplitude .5 --weight .5 --through-mode 8 --max-error-pct 1 --max-elements 96 --out ../plan01
```

四单元集中质量第 1 模态在 c=L=1 和 c=L=1e162 均为 0.48724767920221645 Hz，残差均为 1.3695295060415255e−16。五种共同尺度、三种权重、全部三阶共 45 项与独立均匀网格闭式逐项对照，最大绝对差 3.331e−16 Hz。物理矩阵导出亦保留量纲，各尺度的 K₁₁L=8、D₁₁/L=.25（舍入内）。此前 2⁻⁴⁸、2⁻⁵² 短单元仍以退出码 2 拒绝，未留下输出。

11 项测试通过。两份研究表、三份边界表、两份选网表复算后与既有结果逐字节一致。选网仍在 28 单元首次通过 1% 门槛。判断适用于项目支持的固定端 P1 模型，极端输入须使导出矩阵和频率落入所声明的正规 float64 范围。独立签署 /root/research_methods。

## V5 当前结论 · 方法与实现通过

2026-12-03 UTC，独立复验提交 `04bd91d5347b35537fcce5f34379d6a4b52f389b`、项目树 `dbb250b37da50efd35613b6b4e5c2dd079fd1588`。由 Git 对象导出至 `/tmp/c42-method-v5`。沿用上述环境，另以 mpmath 1.3.0、90 位精度独立计算均匀网格闭式。V4 留下的两类可表示高频误拒均已关闭。

```sh
export OPENBLAS_NUM_THREADS=1
python -B verify.py
python -B lab.py spectrum --elements 4 --length 1 --speed 1.1e308 --weights 0 --modes all --out ../all-high
python -B lab.py spectrum --elements 2 --length .375 --speed 1e308 --weights 0 --modes 1 --out ../ratio-high
python -B lab.py spectrum --elements 4 --length 1 --speed 1.7e308 --weights 0 --modes 2,1 --out ../requested
python -B lab.py spectrum --elements 4 --length 1 --speed 1.7e308 --weights 0 --modes 3,1 --out ../out-of-range
```

V5 从波速、长度的二进制尾数和指数恢复最终频率，先按调用者要求选取模式再恢复有量纲的值。首个高频实例输出全部三阶，最高连续频率 1.6499999999999999e308 Hz、离散频率 1.2939519509012862e308 Hz。第二例即使中间 c/L 会溢出，仍正确得到 1.3333333333333333e308 和 1.2004217548761413e308 Hz。第三例按 2、1 原顺序输出离散频率 1.5305377374670803e308、8.28321054643768e307 Hz；若要求第 3 阶，单点 3 或混合 3,1 都返回 2，均未创建目标目录。

另从下界检验筛选行为。L=1、c=3e−308、a=.5、四单元只取 3,2，成功得到 4.172028835712662e−308 和 2.958741331495199e−308 Hz；只取第 1 阶时频率落入次正规区，按公开边界返回 2。c=L=1e162、三种权重和乱序模态的旧例也通过。上述成功案例的连续及离散频率与按相同输入浮点值构造的 90 位参照最大相对差 3.83e−16。物理矩阵可导出、所选模态的两种频率均在正规数域内仍是前提。13 项测试通过，重跑 study、audit 以及 V4 选网命令所得七张 CSV 与 V4 独立副本逐字节一致。独立签署 /root/research_methods。
