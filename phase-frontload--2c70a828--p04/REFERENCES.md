# 三份参照

2026-12-02 通过网页检索并打开以下资料。这里记录实际用于设计实验的内容，全部系数、示意图、音频和扫描数据由本项目生成。

|参照与读取位置|可借鉴的具体能力|本实验怎样比较，仍有什么差距|
|---|---|---|
|[MIT OCW 6.341, Lecture 3](https://ocw.mit.edu/courses/6-341-discrete-time-signal-processing-fall-2005/aa0fbb84ec39521a7a44e481c7ce0d7c_lec03.pdf)，PDF 第 2、6 页|说明单位圆内的谱因子、符号自由度，并以所有有限前缀写出能量不等式。|逐前缀检验，固定首项正。讲义论证覆盖因果系统，本实验枚举指定实 FIR 的反射族。|
|[Julius O. Smith, Minimum-Phase Filter Design](https://www.dsprelated.com/freebooks/sasp/Minimum_Phase_Filter_Design.html)，网页公式 5.23–5.25|将对数幅度联系到最小相位复对数频谱，并说明倒谱因果性的作用。|把这个条件写成奇、偶长度各自的折叠规则，观察圆周混叠。书中覆盖一般频域设计，本实验有已知短 FIR 阶数，因此可测截断误差。|
|[SciPy signal.minimum_phase 文档](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.minimum_phase.html)，Parameters、Notes 及 Examples|可选择 FFT 长度，homomorphic 模式可选同长度目标或半长度平方根目标。|本实验从幅度 CSV 开始，固定同长度目标。SciPy 的入口接收线性相位 FIR，本项目的非对称反射成员超出该入口的文档条件，因此用显式因子作为独立真值。|

数据均为合成数据，可用仓库脚本复算。未嵌入外部正文、图、声音或代码。运行依赖 NumPy（BSD-3-Clause）和 Matplotlib（Matplotlib License，PSF 衍生）；WAV 导出使用 Python 标准库。依赖通过安装器取得，仓库内不分发依赖包。
