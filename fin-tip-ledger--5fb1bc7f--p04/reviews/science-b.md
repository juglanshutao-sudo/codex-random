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
