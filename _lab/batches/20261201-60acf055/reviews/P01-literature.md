# P01 · 研究问题与文献独立审查

审查任务 `/root/literature`，作者 `/root/p01`。受审 V1 为 `85feba83eac56d6c18ed7150d94cbb63836bbbd6`。核查预案的可反驳性、文献与模型的对应、原始曲线能否支持时间排序，以及结论的适用边界。

## 文献和计算

- 查阅 ALPS「Ising Model」Hamiltonian 段，文档确实写正号交换项、铁磁对应 J<0。Illinois 课程「Writing MCMC」「Heat Bath」确实定义一次随机选点和 N 次组成的一扫，并由两种候选自旋的玻尔兹曼权重求更新概率。Levin、Peres、Wilmer 第 3 章讨论两种核，第 4 章给全变差及最坏初态混合时间。固定初态下的有限观测窗不是这些书中的普适混合时间。[ALPS](https://alps.comp-phys.org/documentation/models/ising/) · [Illinois](https://courses.physics.illinois.edu/phys498cmp/sp2022/Ising/IsingModel.html) · [LPW](https://www.stat.berkeley.edu/~aldous/260-FMIE/Levin-Peres-Wilmer.pdf)
- 独立推导了一项正温度检查。热浴新自旋的条件期望等于两邻居之和乘 tanh(2βJ)/2。对随机选点平均，磁化第 t 步应为 m₀[1−(1−tanh(2βJ))/L]ᵗ。另用一维周期环配分函数的两个转移矩阵特征值验证平衡单位能量，设 u=tanh(βJ)，答案为 −(u+uᴸ⁻¹)/(1+uᴸ)。两式均直接核对 CSV，未调用项目转移函数。
- 实际命令如下。复核程序按四个条件键在原始曲线上重算三项最后一次超带后的步号，并逐列比较摘要。

```sh
python3 -B /workspace/review60/V1-P01/spin_window.py -L 5 --initial 10110 --beta-j 0.45 --steps 63 --out /tmp/review-60-literature-P01/odd
python3 -B /tmp/review-60-literature-P01/probe.py /workspace/review60/V1-P01 /tmp/review-60-literature-P01/odd
```

48 条链、15,408 行曲线重算的时间列全部吻合，主网格 12/12 能量先入带，其中 5 组磁化截尾。全网格对磁化闭式和能量真值的最大绝对差分别为 5.67×10⁻¹⁵ 和 2.23×10⁻¹⁶。另选奇数环长 5、初态 10110 共 128 行曲线，热浴三项时间为 11、24、18，磁化和能量真值的误差分别小于 1.18×10⁻¹⁶ 和 5.56×10⁻¹⁷。打开 readings.png，三栏分别呈现实验、周期反例与交替初态，也能辨认阈值线。

## 审查结论

研究问题与文献比较通过。公开的 12 组仅支持所选初态、相同提案预算、相同绝对阈值和观测至 320 步的排序，不能给截尾磁化时间的精确值。未发现需要更正的 V1 研究结论。L01-1（可选增强）为在说明或测试中补上上述正温闭式，可给首次读者一个独立核查 156 步的办法，无需扩大研究域。

## V3 独立复测

最终快照 `b71cf88733037a25d983aa9c1e84e0d04638f445`。L01-1 已落实。重新生成的奇环解析报告与交付件逐字节相同。主实验仍有 12/12 个能量先入带、5 个磁化截尾，15,408 行曲线的三个时间列复算相符。补充 700 步实验由另一程序从自旋元组的局部能量差构建 SciPy 稀疏算子，用 50 位精度另求热浴磁化闭式。热浴在 4、6、8 自旋各于 332、499、665 步入带，数值曲线与闭式的最大差低于 9.03×10⁻¹⁵。Metropolis 在 6、8 自旋各于 331、419 步入带。补充观测恰能解析原先五个截尾值。边界复测在相邻浮点阈值 0.49999999999999994 和 0.5 分别得 Metropolis TV 截尾和第 4 步入带。

在以下命令中令 `S=/workspace/review60/V3-P01`、`T=/tmp/review-60-literature-P01`。所有数据写入临时目录。

```sh
python3 -B "$S/spin_window.py" -L 5 --initial 10110 --beta-j 0.45 --steps 63 --out "$T/v3odd"
python3 -B "$T/probe.py" "$S" "$T/v3odd"
python3 -B "$S/analytic_check.py" "$T/v3odd" > "$T/v3odd.csv"
cmp "$T/v3odd.csv" "$S/evidence/analytic-odd.csv"
python3 -B "$S/spin_window.py" -L 5 --beta-j 0 --epsilon 0.49999999999999994 --steps 60 --out "$T/v3below"
python3 -B "$S/spin_window.py" -L 5 --beta-j 0 --epsilon 0.5 --steps 60 --out "$T/v3equal"
python3 -B "$T/extended.py" "$S"
```

最终裁定：研究问题、文献、原始及补充结论通过。对正温度临界值，文稿准确把保护带称作经验筛查；本次接受限于所报告的有限时间与有限环。
