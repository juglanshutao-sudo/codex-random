# 独立研究审查 · 相对符号可辨识性

审查者 /root，未参与本项目实现。源码固定为提交 2f3b0f2dd5346e19df8317681a61092338dc0695。Linux x86_64，Python 3.12.14。已核对冻结的问题、范围、实现、原始结果及研究参照。

用独立的指数矩阵离散傅里叶变换计算两个脉冲。Hann 窗长128、步长16，间隔128与127的相对符号都未改变幅谱；间隔53则幅谱相差0.565。实现与直接计算的幅值差不超过1e-15。Jaganathan 等的定理需给定非零支撑及重叠条件；已知模板判别并不证明盲解唯一。作者的加速投影与梯度传播初始化是盲估计器，不能把符号猜对一次当作恢复证明。

新反例提示步长、零端点与脉冲对齐可使名义窗口宽度高估互相作用的范围。建议把从实际帧读出的连接证据与名义距离并列，分别报告准确相等和噪声中不可判。

实际运行 `OPENBLAS_NUM_THREADS=1 python docs/reviews/literature_probe.py .`。[运行输出](literature-probe.txt)

- [Jaganathan, Eldar & Hassibi, STFT Phase Retrieval: Uniqueness Guarantees and Recovery Algorithms](https://arxiv.org/pdf/1508.02820)
- [Perraudin, Balazs & Søndergaard, A Fast Griffin–Lim Algorithm](https://perraudin.info/publications/perraudin-note-002.pdf)
- [Průša, Balazs & Søndergaard, A Non-iterative Method for (Re)Construction of Phase from STFT Magnitude](https://arxiv.org/pdf/1609.00291)
