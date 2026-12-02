# P01 文献与假设评审

批次 20261201-993475da。独立评审任务 `/root/research_sources`，2026-12-01。审阅版本 `864d26c6623eff7aba84551ccb30f66187b8d600`。范围为研究基线、参考周期和 V1 三个假设。结论为通过，支持限于声明的力调用预算、振幅和 80 周期窗口。

## 核对原文

Hairer、Lubich 与 Wanner 第 4 节从修正微分方程解释 Verlet 的哈密顿结构，第 5 节讨论长时间能量行为。原文给出了结构和误差的解释，三个积分器在本项目固定预算下的名次仍须由实验给出。README 对漂移和最大能量偏差分别量化，归因与原文相符。[原文 PDF](https://www.math.mcgill.ca/gantumur/docs/down/gniverlet.pdf)

非线性单摆论文第 II 节将周期写成依赖能量的完全椭圆积分。SciPy 定义的参数是模数的平方；项目使用互补参数 cos²(A/2) 传给 ellipkm1，与从释放点到最低点为四分之一周期一致。[作者稿](https://arxiv.org/abs/2108.09395) · [SciPy 参数定义](https://docs.scipy.org/doc/scipy/reference/generated/scipy.special.ellipk.html)

## 实际复核

在项目目录运行 `sha256sum -c protocol/v1-data.sha256`，三项归档均匹配。`python protocol/v0_probe.py` 的四次事件与参考时间最大差为 6.99×10⁻¹³。另以 Python 标准库对 4∫₀^(π/2) [cos²(t)+cos²(A/2)sin²(t)]⁻¹ᐟ² dt 做 2,048 等分复合 Simpson 求积；与 48 条记录中的周期最大绝对差为 2.49×10⁻¹⁴。[判据](../protocol/preregistration.md) · [逐次记录](../evidence/sweep/runs.csv)

独立按振幅、预算分组重算。H1 的三项 |Verlet 漂移|/|RK4 漂移| 依序为 6.03×10⁻⁷、3.92×10⁻⁸、6.57×10⁻⁹，均低于 0.1。H2 的前五间隔偏差比为 0.0298115，低于 0.5。H3 先剔除跨过势垒或少于六次共同过零的组，再按绝对误差排序并要求领先超过 10⁻¹⁰。15 个合格组里有六个反例。振幅 0.3 的 32、64、128 档由 Verlet 赢能量、RK4 赢计时，振幅 1.5 的同三档由 Verlet 赢能量、保辛 Euler 赢计时。[过零记录](../evidence/sweep/crossings.csv)

## 出版意见

本范围无阻断问题。数值反例足以推翻“能量与计时总有同一优胜者”的全称命题。它们不能建立随机样本的胜率，作者已明确限定实验矩阵。先前批次登记能确认研究问题；包含具体阈值的项目协议与 V1 数据首次出现在同一仓库快照，单凭该 Git 历史无法独立证明两者生成的先后。

## V3 独立复核与最终判定

复核版本 `b25c329ce73e232588da6c917bc2e6280ada8a94`，评审任务 `/root/research_sources`。两种释放点的初始哈密顿量均为 2 sin²(A/2)。摆动对称性给出转折点释放到首次向下过零为 P/4，最低点向上释放为 P/2。所引单摆论文亦在相同能量下讨论初始点与级数收敛性的关系。这里获得的是指定积分器、步长与截止时间下的数值逃逸表。[原文](https://academic.oup.com/qjmam/article/75/4/347/6694941) · [追加协议](../protocol/phase-study.md)

从 120 条运行记录按振幅、算法、预算配对，逐对核对步数、力调用数、步长及初始能量一致。用未取模的最大绝对角度与 π 比较，独立得到 37 对均在井内、20 对仅最低点释放逃逸、3 对均逃逸。另运行 `python -B phase_study.py --amplitudes 3.12 --calls 256 --periods 80 --out /tmp/lit-pend-993475da-v3`，重现 3 对中的 2 对仅最低点释放逃逸。Verlet 首次记录越界在 4.7137508294，另一释放方式有 80 次向下过零。报告清楚将逃逸时刻界定为采样端点。[逐次运行](../evidence/phase/runs.csv) · [配对结果](../evidence/phase/pairs.csv)

**最终判定为通过。** 既有设想在相同轨道和工作量下得到了可复核的反例。20/60 描述有限网格，论文和实验均未为它赋予随机概率或新的渐近误差定律。
