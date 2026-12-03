# 方法与实现独立评审 B

## V1 · 1d403524b3a39d08f9bc89ac358f96e40bbb992e

**登记范围内通过。** 七项作者自检、公开 sweep 与 replay 均成功。对 60 种物理条件，我们独立重建无量纲边值问题 y″=(mL)²y、y(0)=1，右端 y′(1)=−(mL)(hₜ/h)√Bi·y(1)。用 SciPy 通用配点法求解，以 −kAθ_b y′(0)/L 还原基部热流，60 个 Robin 基线与其相对差的最大值为 2.68×10⁻¹²。60 种物理条件各计一次、240 个网格行各计一次的设计合理；登记范围内有 30 种物理条件的修正长度误差超过 1%。

**连续参数的验收例。** 修正长度扩展 A/P 等价于给真实尖端接入绝热延长段。它对应特定 Robin 边界 hₜ/h=tanh(√Bi)/√Bi。这个比值低于 1，并随 Bi 变化。Bi=0.05 时，解析零误差点在 0.9836600546044751。新运行中，mL=0.2、1、2 在此比值处分别得到 0、1.34×10⁻¹⁶、0 的相对误差。在 mL=0.2，把比值改至 0.95 或 1，误差从 +1.692% 跨到 −0.7994%。登记的 0.25 与 1 两档间已包含这一符号转换，四个固定比例的表不能给用户读出交点。若提供连续的尖端边界选型，验收应含多个 Bi 和 mL，复现解析交点、跨点符号与 1% 阈值分类，区分有符号误差零点和绝对误差两方法打平点。

复跑环境为 Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0。从仓库根目录执行以下命令。

```sh
project=fin-tip-ledger--5fb1bc7f--p04
checkout=$(mktemp -d)
tree=$(git rev-parse '1d403524b3a39d08f9bc89ac358f96e40bbb992e:fin-tip-ledger--5fb1bc7f--p04')
git archive "$tree" | tar -x -C "$checkout"
probe="$PWD/$project/reviews/science-b-evidence/probe-v1.py"
(cd "$checkout" && OPENBLAS_NUM_THREADS=1 python "$probe")
```

[独立配点法与交叉点实验](science-b-evidence/probe-v1.py) · [命令与计算结果](science-b-evidence/run-v1.txt)


## V3 最终复验 · 49f707c9e3828c4d473888c24d01df0ab17a34b1

**通过，V1 要求的连续系数比与近似选型差距已闭合。** 冻结 V3 重跑原 60 条独立通用配点法热流与零偏差实验，最大相对差仍为 2.68×10⁻¹²。通过公开 band 和 replay 生成六组冷基底算例，覆盖零容差、0.3%、1%、100% 及 300%。对每个正容差条件和两种近似，各用独立双曲函数热流在 302 个尖端比上检查区间归属，并验证每个有限正端点确有声明的误差。检查误差打平点两侧的优胜方法切换及零偏差点，两者均与单独计算的热流一致。Bi=0.05、mL=0.2 时，修正长度法 1% 合格区间为 [0.96361456, 1.00414560]，零容差退化在 0.98366005；Bi=0.09、mL=3 时，两种方法均为 [0, +∞)。公开输出、连续边界与原有物理基线在此次检查范围内通过。

从仓库根运行，取本节 SHA 对应的项目树。

```sh
project=fin-tip-ledger--5fb1bc7f--p04
sha=49f707c9e3828c4d473888c24d01df0ab17a34b1
checkout=$(mktemp -d)
git archive "$(git rev-parse "$sha:$project")" | tar -x -C "$checkout"
probes="$PWD/$project/reviews/science-b-evidence"
(cd "$checkout" && OPENBLAS_NUM_THREADS=1 python "$probes/probe-v1.py" && OPENBLAS_NUM_THREADS=1 python "$probes/probe-v3.py")
```

[原独立实验在 V3 的输出](science-b-evidence/v1-probe-on-v3.txt) · [新增独立实验脚本](science-b-evidence/probe-v3.py) · [新增实验输出](science-b-evidence/run-v3.txt)
