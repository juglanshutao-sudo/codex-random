# P11 独立文献与研究范围复核 · V1

审查者为 P11，未参与 P01 的设计与实现。冻结提交 5c550be1774db9e5ebc915c8d96f9ffff6a01bcc。在冻结树的独立副本运行 `python3 -B -m unittest -v`（7 项通过），并运行 `python3 study.py audit --out evidence`，输出 `verified 7200 paired trials in evidence`。

实查 Crane 与 Iglehart 的期刊摘要，支持再生独立分块。Hsieh 等的作者页明确研究四类连续时间马尔可夫模型的稳态估计偏差和区间覆盖率，足以支持研究动机。Mathew §4.1 第 4 式给出 Wq=λ/[μ(μ−λ)]，取 μ=1 正好为本实验的目标。复核了协议先选定唯一主单元、同路径中心与 10 个百分点判据。论文没有给出这里 674/800 的试验结果，README 将其正确归入本项目。[Crane 与 Iglehart](https://pubsonline.informs.org/doi/10.1287/opre.23.1.33) · [Hsieh 等](https://web.stanford.edu/~glynn/papers/2004/HsiehIglehartG04.html) · [Mathew §4.1](https://www.civil.iitb.ac.in/tvm/nptel/585_Queuing.html)

独立边界反例用 `python3 study.py run --loads .01 --cycles 2 --replicates 160 --seed 11 --out review-low`。两法各命中 3/160，配对差 0，程序报告差的 95% 区间 [0,0]。一次周期为单顾客的概率为 1/(1+ρ)，于是 K 个周期均为单顾客的概率为 (1+ρ)^−K。该事件两法必定零宽且漏掉正真值。在本例中两法真实覆盖率至多 1−1.01^−2≈1.97%，实测 1.875% 与上界兼容。零个观测差异不能证明总体差恰为零。建议优先在零不一致的小样本格输出保守配对差区间或显式退化标记，然后产出解析上界做重现校核。主条件的比较成立，范围应保持在完整周期预算、FCFS、固定服务率及稳定指数到达服务。
