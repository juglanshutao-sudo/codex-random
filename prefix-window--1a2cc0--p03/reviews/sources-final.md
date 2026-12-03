# P03 独立问题与文献终审

**通过。** 评审人 /root/research_sources，最终审阅提交 `b575a44c`，2026-12-03 UTC。已重查最小增益修订，并在该提交重跑 `python -B verify.py` 与 `python -B verify_noise.py`，各四项测试通过。另跑 `python -B reviews/sources-probe.py` 和 `python -B noise.py study --out <临时目录>`，重新生成的 paired_noise.csv.gz 与冻结文件逐字节一致。

初始登记的几何条件、4,896 行无噪主矩阵与 V3 的独立噪声试验分别声明。重复 V1 自定义反例，g=0.999999997 保留 32 个载波，δ=0 的 EVM 为 1.4363×10⁻⁸；g=0.999999999 使四个数学非零载波被屏蔽，28 个保留载波 EVM 为 1.743×10⁻¹⁶。V2 现记录数值零、低于阈值的非零及条件数，并把原 EVM 容差限定于登记信道。最终版本验证 10⁻⁷⁷ 至 10⁻¹⁰⁰ 的单抽头，有可表示方差时保留数值，超过 binary64 范围时输出 null 与原因。以 10⁻⁸⁰、25 dB 的测试为例，ZF 期望 MSE 约 3.1623×10¹⁵⁷，方差已超范围。

Tse 与 Viswanath 第 3.4 节给出合法 CP 窗上的 DFT 对角化。附录 A.3–A.4 的线性估计、均方误差和白噪声模型可化到本实验标量形式。最小化 |GH−1|²+N₀|G|² 得 G=H*/(|H|²+N₀)，单位能量 QPSK 下成立于目标线性软估计。越界频谱含与数据有关的干扰，V3 继续使用已固定权重并报告实测。时间频率偏移估计质量和误码率仍不在测试内。[作者教材 §3.4](https://web.stanford.edu/~dntse/Chapters_PDF/Fundamentals_Wireless_Communication_chapter3.pdf#page=48) · [附录 A 线性估计](https://web.stanford.edu/~dntse/Chapters_PDF/Fundamentals_Wireless_Communication_AppendixA.pdf#page=19)

逐行核对所有配对键，得到唯一的 12,288 对，每对含两种估计器，共 24,576 行和 96 组。零陷信道的全部 6,144 行严格满足全载波 MSE=(28×保留集 MSE+4)/32；平坦、δ=0、25 dB 的 256 个实现得正则化 MSE 均值 0.0031975，解析为 0.0031523。深凹越界的正则化 MSE 从 25 dB 的 0.170001 升至 40 dB 的 11.448646。同一数据、同一连续噪声、同一频点集的配对公平。全部组与给定数据后期望的偏离最大 1.926 个解析标准误。图的安全与提前一格两栏保持同一误差尺度。结论限于四组数据、指定静态信道、无频偏和已知白噪声方差。

从项目根目录运行 `python -B reviews/sources-final-check.py`。[独立原始表核对](sources-final-check.py) · [本次实测](sources-final-output.txt) · [V3 原始均值表](../evidence/v3/groups.csv)
