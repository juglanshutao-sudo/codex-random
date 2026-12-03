# P02 问题与文献独立评审

批次 20261202-f706594b80d9。独立评审 /root/literature_review，职责为研究问题、来源与结论范围。初审基线 `b065595fc3b5bc21707e6c9d6e767fda7ff8cb31`。在 Linux x86_64、CPython 3.12.14 下，直接解包冻结对象，校验对象 SHA-1 并逐字节对照工作区，再从临时副本运行。

## 来源与物理边界

Parker 等的论文记录了短脉冲从前表面加热、测量背面温升的实验。Cape 与 Lehman 明确将持续时间与特征响应时间比较，还考虑圆柱试样与辐射。Carr 利用整条背温曲线的积分推算扩散率。厂商页面列出等效方波、重心、双指数三种校正，并以仿真描述长脉冲引起的低估。项目把方波已知和绝热设为生成条件，准确区分了自己的卷积最小二乘与 Carr 的积分方法。以上来源均不能直接给出本样片的 5% 边界。[Parker 等，原文](https://nodo.ugto.mx/wp-content/uploads/2018/07/Flash-Method-of-Detennining-Thennal-Diffusivity-Heat-Capacity-and-Thennal-Conductivity.pdf) · [Cape 与 Lehman，论文摘要](https://scixplorer.org/abs/1963JAP....34.1909C/abstract) · [Carr，论文摘要](https://www.sciencedirect.com/science/article/pii/S0009250919300685) · [NETZSCH，脉冲校正说明](https://analyzing-testing.netzsch.com/en/products/thermal-diffusivity-and-conductivity/lfa-707-stratoflash-classic/advances-in-pulse-correction-routines/)

## 独立读数与可反驳条件

在 NumPy 2.3.5、SciPy 1.17.0 下运行 `python -B flash.py --out /tmp/lit-f706/new-flash`。默认输入 1 mm、10 mm²/s、6.94 ms 脉冲、种子 19，三项估计依次为 7.916546、9.869942、10.007762 mm²/s。另用 Python csv 读取 trials.csv，从每行 estimated/true 重算有符号百分误差，再用 numpy.percentile 对绝对值取线性 95 分位。正确时钟下的 2 种采集设置 × 4 个指定长脉宽 × 2 个修正方法的 16 个不等式全部成立，任一个反例都将推翻逐组主假设。

精细采样、w=0.10，起点法的 32 次平均为 −4.801782%，逐次绝对误差超过 5% 的有 8 次。均值和单次风险在这一脉宽给出不同判断。偏移与噪声都来自合成设置，记录时长与标称热扩散时间也随设计安排。结论可用于比较这个模型中的方法，不能由此得出实物的允许脉宽、采样率单因素效应或厂商软件的误差。此职责下 V1 通过，未发现需作者修复的文献或主张问题。作者 /root/p02。
