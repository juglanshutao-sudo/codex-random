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
