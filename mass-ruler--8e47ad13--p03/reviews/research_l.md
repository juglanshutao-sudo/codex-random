# 问题与已有工作评审 · Mass Ruler

评审任务 `/root/research_l`，未参与实现。V1 提交 `f9f7b3a9c5812c99fb899b0ee3f07f81de5dbe6f`，`evidence/trials.csv.gz` SHA-256 `a0e1d2c5e5e762acf3fd2d8d69fe7900fe15aa590a39382bb6af64aa9d35557b`。环境为 Linux x86_64、CPython 3.12.14。命令均从项目目录调用，计算产物写入 /tmp。

## 一手参照和推导

逐项核对 SIAM 书目、Duke 的 EMD 论文摘要、Stanford 第 15 讲 PDF 中的半 L1 定义和 SciPy 的 CDF 积分公式。均对应项目方法。取参考位置 X，整体平移的任何耦合至少花费两均值之差 s，直接把 X 送到 X+s 恰好达到 s。混合以概率 e 移到 X+D，同理有上下界 eD。TV 由两份分布的重叠质量得出；只有远移部分支撑集不相交时 TV(P,C)=e。因此严格分歧区 s/D<e<min(s/w,1) 的推导充分，改用无序类别坐标会破坏 W1 解释。[Vallender](https://doi.org/10.1137/1118101) · [Rubner 等](https://scholars.duke.edu/publication/802399) · [离散 TV](https://web.stanford.edu/class/cs265/Lectures/Lecture15/l15.pdf) · [SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.wasserstein_distance.html)

本例贡献是具体参数边界、近边界与平局试次的计数和可复算数据。距离定义、计算法及广义地面距离的用途均已有文献。`c8a7cbc` 的协议与试探先于完整实验，H2 的两个样本数及 H3 的 10% 和 Wilson 置信判据均可查。

## 重跑与核查

verify.sh 在 /tmp 调用后重建 72 组总体、43,008 次试验及 84 个分组汇总，并通过 6 项测试。`python3 -B experiment.py --out /tmp/mass-l-independent --seed 20267 --reps 1024` 的新结果如下。列顺序是经验上选 S、选 C 和平局次数，每行分母 1,024。

| D | e | n | S | C | 平局 |
|---:|---:|---:|---:|---:|---:|
| 32 | 1/16 | 16 | 702 | 314 | 8 |
| 32 | 1/16 | 512 | 1023 | 1 | 0 |
| 16 | 15/256 | 512 | 394 | 628 | 2 |
| 16 | 17/256 | 512 | 646 | 373 | 5 |

两侧反向选择概率的 Wilson 下界分别 35.54% 和 33.53%，均高于 10%。查看了原图 `evidence/rank-boundary.png`，左图展示总体严格区域，右图显示有限样本的选择及区间，横标注明是离散条件。这里的区间只描述 Monte Carlo 选择频率。

## L-1：论文作者拼写

README “方法出处”把 SIAM 作者 S. S. **Vallender** 写作 **Vallander**。DOI 对应正确论文，公式和结果不受影响。建议负责人 /root/p03 按 DOI 正式署名勘误。**初判**：三项主张在声明范围内获得支持，文献勘误待核。

## V2/V3 独立复验

读回提交 `3aa9fe0fc94a7b656c87167e0b24a634c0731f0c` 的 README，姓名现为 Vallender，与期刊 DOI 一致，L-1 已关闭。point_limit.py SHA-256 `cd424d2a965639609e35b678edf6a5047baa4c0774b114b52862cc4d9445baa0`。执行 `python3 -B point_limit.py | diff -u evidence/point-limit.csv -` 返回零。

我用整数多项式相乘重建全部 15 行。若 e=a/b，从常数 1 开始乘 n 次 `(b-a)+az`，第 k 项系数除以 bⁿ 就是远端有 k 点的概率。依 kD−ns 的正、零、负分别求和。与 CSV 的最大绝对差为 4.83×10⁻¹¹ 以下，符合表格以十位小数展示的舍入精度，计算本身使用精确分数。当 e=1/16、s=1、D=16，n=15/16/17 的平局概率依次为 0、437893890380859375/1152921504606846976、0。单箱中 P、S 样本的位置固定，只有混合候选的 K 随机；这一条件说明为何整除判据不能直接用于 V1 的四箱样本。**V3 结论**：单箱有限样本的解析扩展在声明范围内获得支持，L 通过。
