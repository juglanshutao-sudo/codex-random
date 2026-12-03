# 方法与实现独立评审 B

## V1 · da7fa96433d707cdf5a793b7d5309c0334a7e4b5

**预注册判据通过。** 我从冻结目录树导出源码，运行六项作者自检和公开扫描入口，独立对三个几何作连续参考计算。48 个算例复现 192 行数据；64 段的最坏 J 误差为 0.07931%。代码按各方向实际格距离散，在同一截面、材料与载荷下比较方法，J 与转角的分母各为自己的级数参考值。

用双重正弦展开直接求解连续矩形上的零边界 Poisson 问题。取短边为 1，长边为 a，J 为 256a/π⁶ 乘以 1/[i²j²(i²/a²+j²)] 在正奇数 i,j 上的和。截到 999 后用两条独立的正项尾上界包住误差。a=1、2.375、12.8 时，项目参考值分别高于独立截断值 1.16×10⁻¹⁰、8.69×10⁻¹⁰、1.15×10⁻⁷ mm⁴，全部落入截断误差预算。非整数比例样例还覆盖了两轴不同网格间距。

**应用差距。** 扫描只识别 J 的 5% 交点。a/b=12.8 时薄带的 J 偏高 5.1788%，转角的绝对偏差却为 4.9238%，相同限值会给出相反的选用结论。验证下一阶段的物理选型能力时，可要求分别导出 J、转角的 5% 区间，对每个区间独立检查两端符号，并在 12.8 的非注册点返回不同的达标状态。两个误差满足 eθ=−eJ/(1+eJ)，这也构成不依赖第二套差分程序的检查条件。

复跑环境为 Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0。从仓库根目录执行以下命令。

```sh
project=torsion-table--5fb1bc7f--p01
checkout=$(mktemp -d)
tree=$(git rev-parse 'da7fa96433d707cdf5a793b7d5309c0334a7e4b5:torsion-table--5fb1bc7f--p01')
git archive "$tree" | tar -x -C "$checkout"
probe="$PWD/$project/reviews/science-b-evidence/probe-v1.py"
(cd "$checkout" && OPENBLAS_NUM_THREADS=1 python "$probe")
```

[冻结版本独立实验脚本](science-b-evidence/probe-v1.py) · [命令与完整输出](science-b-evidence/run-v1.txt)


## V3 最终复验 · 8f565fb5fa9028ab486bea2c2fe9b12326919980

**通过，V1 提出的选型差距已闭合。** 在冻结 V3 重跑原双重正弦参考及 12.8∶1 单例，额定 5% 时 J 为 outside，转角为 within。薄带的两项连续合格起点分别为 13.23522645 和 12.60497755。补充用 mpmath 1.3.0 的 40 位运算，将奇数项极限和写为 (1−2⁻⁵)ζ(5)，再扣除随 r 指数衰减的部分，对 5%、0.002%、独立选择的 0.0137% 各做两种近似、两种观测量、311 个宽厚比的分类比对，共 3,732 项全部一致。每一个返回的跨界区间还分别验证了独立参照的两端异号及区间宽度小于 10⁻⁷。Green 公式在 0.002% 的 J 结果确实存在两段合格区间，约为 [2.66546934, 2.77390115]、[13.07406312, 32]。方法与核验覆盖登记的实心矩形模型和补充值域。

从仓库根运行，取本节 SHA 对应的项目树。

```sh
project=torsion-table--5fb1bc7f--p01
sha=8f565fb5fa9028ab486bea2c2fe9b12326919980
checkout=$(mktemp -d)
git archive "$(git rev-parse "$sha:$project")" | tar -x -C "$checkout"
probes="$PWD/$project/reviews/science-b-evidence"
(cd "$checkout" && OPENBLAS_NUM_THREADS=1 python "$probes/probe-v1.py" && OPENBLAS_NUM_THREADS=1 python "$probes/probe-v3.py")
```

[原独立实验在 V3 的输出](science-b-evidence/v1-probe-on-v3.txt) · [新增独立实验脚本](science-b-evidence/probe-v3.py) · [新增实验输出](science-b-evidence/run-v3.txt)
