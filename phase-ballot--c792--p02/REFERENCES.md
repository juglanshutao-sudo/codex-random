# 方法参照

资料查阅日期为 2026-12-01 UTC。实验数据由程序合成，所有计算及文字独立编写。外部文章的图和示例代码均未随项目分发。

| 实际查阅的成果 | 比较的能力 | 本实验采用的方法与保留的差距 |
| --- | --- | --- |
| Julius O. Smith III，《Spectral Audio Signal Processing》，[峰值插值推导](https://www.dsprelated.com/freebooks/sasp/Quadratic_Interpolation_Spectral_Peaks.html)与[偏差章节](https://www.dsprelated.com/freebooks/sasp/Bias_Parabolic_Peak_Interpolation.html) | 在三个相邻谱点上求抛物线顶点，说明非抛物线窗主瓣造成的系统偏差，并分析补零 | 使用对数幅度上的顶点并与相同频谱的最大频点配对。固定的第一阶段比较把 FFT 长度设为记录长度，以便单独测量插值收益。 |
| M. Gasior、J. L. González，2004，[AIP 发表版本](https://doi.org/10.1063/1.1831158)，[CERN 书目条目](https://cds.cern.ch/record/720344)，[作者 PDF，尤见图 1 和表 1](https://mgasior.web.cern.ch/pap/biw2004.pdf) | 区分对线性幅度和对数幅度的拟合，比较不同窗的峰形、旁瓣和理想谱插值误差 | 采用论文称为 Gaussian interpolation 的对数幅度二次拟合。增加随机噪声和近邻音，保留错误选峰。第一阶段只比较矩形窗和周期 Hann 窗，未覆盖论文的多种 Gaussian 窗。 |
| F. J. Harris，1978，[On the Use of Windows for Harmonic Analysis with the DFT](https://doi.org/10.1109/PROC.1978.10837)，[原文副本](https://www.cs.cmu.edu/afs/cs/user/bhiksha/WWW/courses/dsp/spring2013/WWW/schedule/readings/windows_comparison2_harris.pdf) | 将相干增益、扇形损失和主瓣宽度联系到宽带噪声及邻频干扰 | 报告最大频点的窗增益校正幅度，并按已知目标频率测量相邻谱线下的误差。该单峰读数无法估出两个独立频率，也未复现论文的完整窗族与动态范围表。 |

运行时调用 NumPy 的实数 FFT，遵守默认变换归一化和奇偶端点约定。周期窗的公式与 SciPy 的频谱分析形式一致。NumPy 采用 BSD-3-Clause，其发行包自带相应许可。SciPy 仅供交叉检查，项目运行不需要安装。所引书籍和论文保留各自版权。[NumPy rfft](https://numpy.org/doc/stable/reference/generated/numpy.fft.rfft.html) · [SciPy Hann](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.windows.hann.html) · [NumPy 许可](https://numpy.org/doc/stable/license.html)
