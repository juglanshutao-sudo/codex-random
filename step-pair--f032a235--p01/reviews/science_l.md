# P01 文献与问题初审

2026-12-01 18:26 UTC。独立评审任务 /root/science_l，职责 L。被审路径 step-pair--f032a235--p01，SHA cba9d34410fadbe9a4111902ee6a3bd943dffea3。Linux 6.18.64 x86_64、CPython 3.12.14。以 git archive 精确解包到 /tmp/f032-L/P01；项目源未修改。

三项原文均经核对。Skeel 的第 (2)–(4) 式已给出完整速度矩阵、两段恒步迹和任意小最大步仍可不稳定的构造；其示例的一端为 2。Hairer–Lubich–Wanner §1.4–1.5 区分伴随 Euler 的两种复合以及剪切流，A 对应半踢、整漂、半踢。Richardson–Finn §2 研究时间驱动余弦调制的参数共振，并区分相空间控制。项目合理定位为严格内部的二周期、闭式带边和有限窗辨认实验；三项来源均支持相应背景。[Skeel](https://tlakoba.w3.uvm.edu/math6737/paper_Verlet_VariableStepSize.pdf) · [Hairer 等](https://www.math.mcgill.ca/gantumur/docs/down/gniverlet.pdf) · [Richardson 与 Finn](https://arxiv.org/pdf/1108.0322)

独立算例在项目目录用 python - 运行，标准库 Fraction，从两个坐标基依次做六次剪切，读取 results/grid.csv 的 u、w 为精确十进制。逐点检查两列决定的行列式、半迹和标签。实际输出为 bounded 1235、exponential 282、linear 4、mismatches 0。四个线性点是 (9/10,8/5)、(5/4,39/20) 及其交换。另对 (4/5,19/10) 得 c=-12599/10000、谱半径 2.026286332080629、每物理时间对数增长 0.2615573054099534，衰减特征值 −0.49351366791937107。声明“可以增长”必须按增长特征方向或传播算子解释，正文已给出该限定。按相同每两步物理时长比较均值恒步合理；单独端点固定步的不同物理时长已明确。

**L1（结果呈现，建议修订）。** README.md 第 50–56 行的主网格零误判表准确；近带一段只给“可靠识别”所需时间，没有明确在若干窗口会给出错误的确定标签。命令为从 results/edge_windows.csv 以 n=32、128、512 筛选，比较 diagnosis 与 label。14 个压力点的（正确、错误、未决）分别为 (3,8,3)、(6,4,4)、(9,4,1)。在 u=8/5、w=9/10±10^-6 上，两个真实标签分别为 bounded、exponential，但 512 周期均判 linear。建议把这一项具体反例与窗口列在网格表旁。复验要求用现有 CSV 重算并与 README 的标签与数目相符。该问题影响短窗口诊断读法，不影响精确谱分类。

初审结论为在明确的范围内支持数学分类和远带实验，近带的有限窗读数应突出实际误判。未做新的步长分布假设。
