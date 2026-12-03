# 方法与实现独立评审 B

## V1 · fc0786aa9944ebef3d2da02016482fa5a8779570

**频谱与登记结论通过，包含等号的频带判定存在可重现错误。** 冻结源码运行公开 study、五项自检及五次自定义 analyze。积分窗、入射功率分母和面积／长度公差在三方案间一致。额外以面积 S₁、S₃、Sₘ 独立计算实数功率式：令 A=(S₁−S₃)²/(4S₁S₃)、B=(Sₘ²−S₁S₃)²/(4S₁S₃Sₘ²)，则 R=g/(1+g)，g=A cos²θ+B sin²θ。五组条件、三方案各 361 个采样上，独立式与项目频谱的最大差低于 6×10⁻¹⁶。额定 5% 判据的登记结果得到复现。

**反例与影响。** 取 1 cm² 至 9 cm²、长度误差 +13%、面积误差零、64% 阈值。直连反射功率严格等于 (8/10)²=64%，整个 0.1–1.9 窗都满足 ≤64%。报告因浮点值 0.6400000000000001 判作 outside、带宽 0。几何级及算术级的谱最大值同样正好 64%，却均在约 1.7699115 f₀ 处给出假带缘。把进出口同时乘以 0.1，无量纲模型相同，这次三条带宽均正确为 1.8。对 9/1 反向工况也恢复满窗。直接比较浮点数会将一个舍入误差放大为整个频带分类的变化。

**验收。** 以上两组比例缩放及反向用例在精确等阈值时都应为左右删失、宽 1.8。在阈值分别略高及略低 64% 的用例中，直连和有中段模型应正确区分全窗、设计点失效或真实带缘。应同时检查孤立驻点触碰阈值、两侧均满足时保持区间连通。独立功率式和登记网格仍可用于精度回归。

复跑环境为 Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0。从仓库根目录执行以下命令。

```sh
project=duct-quarter--5fb1bc7f--p03
checkout=$(mktemp -d)
tree=$(git rev-parse 'fc0786aa9944ebef3d2da02016482fa5a8779570:duct-quarter--5fb1bc7f--p03')
git archive "$tree" | tar -x -C "$checkout"
probe="$PWD/$project/reviews/science-b-evidence/probe-v1.py"
(cd "$checkout" && OPENBLAS_NUM_THREADS=1 python "$probe")
```

[独立频谱与相等阈值实验](science-b-evidence/probe-v1.py) · [命令与带缘输出](science-b-evidence/run-v1.txt)


## V3 最终复验 · 19479f602d45c85667343874fd589178c9951ff3

**通过，V1 中等阈值误失整带的问题已闭合。** 重跑原频谱对照并再次取 1→9、0.1→0.9、9→1 的等阈值反例，三种方案都正确覆盖整个扫频窗。另将阈值设为 63.99999% 与 64.00001%，直连分类能区分两侧。新增最优频率和对应频带另用面积实数功率公式解析求根。长度偏差 +19% 与 −19%、阈值 1.5% 时，设计点都在带外；仍可找回 [0.79075186, 0.88992040] 与 [1.16172188, 1.30741393] 两个分别对应两种长度的离设计点频带。六组条件的区间端点最大绝对差为 1.15×10⁻¹³ f₀；这也覆盖了刚越过 64% 的驻点附近及双端删失。结论签署在其无耗一维模型、规定扫频窗和用户入口内。

从仓库根运行，取本节 SHA 对应的项目树。

```sh
project=duct-quarter--5fb1bc7f--p03
sha=19479f602d45c85667343874fd589178c9951ff3
checkout=$(mktemp -d)
git archive "$(git rev-parse "$sha:$project")" | tar -x -C "$checkout"
probes="$PWD/$project/reviews/science-b-evidence"
(cd "$checkout" && OPENBLAS_NUM_THREADS=1 python "$probes/probe-v1.py" && OPENBLAS_NUM_THREADS=1 python "$probes/probe-v3.py")
```

[原独立实验在 V3 的输出](science-b-evidence/v1-probe-on-v3.txt) · [新增独立实验脚本](science-b-evidence/probe-v3.py) · [新增实验输出](science-b-evidence/run-v3.txt)
