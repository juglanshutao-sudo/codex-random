# P01　研究问题与文献独立审查

审查者 /root/demand，冻结基线 a349e083，逐文件从该提交读出。目标是核对 Δt/R=2 的意义、端点与区间均值的物理含义，并用精确有理数和网格外雨峰检验结论。

**文献。** HEC-HMS 的 Clark 模型式 (2)–(6) 将蓄量、步末出流和段均出流分开。Szilágyi 式 (8)、(10) 分别给出相同矩形雨量情况下的差分与指数递推，论文以出流失去正性描述「不稳定」。退水放大因子 (2−x)/(2+x) 对 x>2 仍有绝对值小于 1。项目把负值与振幅发散区分开，符合衰减方程的放大因子分析。单库、固定 R、分段常值输入限定了水文结论。[HEC-HMS](https://www.hec.usace.army.mil/confluence/hmsdocs/hmstrm/transform/clark-unit-hydrograph-model) · [Szilágyi 原文](https://snr.unl.edu/szilagyi/PP17.pdf) · [Langtangen](https://hplgit.github.io/INF5620/doc/pub/H14/decay/html/._main_decay003.html)

**独立执行。** 仓库根运行 `python -B _lab/batches/20261202-713f199d/reviews/P01/literature-probe.py reservoir-step--713f--p01`。脚本从产品 CLI 取输出，另用 Fraction 推出首个退水端点 2x(2−x)/(2+x)²。x=4 为 −4/9，与冻版一致。两个合法十进制比值 1.99999999999999999、2.00000000000000001 的数学符号分别为正、负，但冻版对两者均输出 0 并写入验收通过。假设默认六组成立，任意接受的精确比值在此处被错误分类。[脚本](literature-probe.py) · [原始输出](literature-v1.txt)

**必要修正。** 保留原有理数判据并正确处理不可辨邻点，或者对该范围给出明确输入诊断。增加横跨阈值的回归样本。另有率为 1 的 0.1–0.2 h 入流，R=1、Δt=4 的精确峰为 0.09516258 m³/h，4 h 端点最大仅 0.00212886 m³/h。低估 97.76% 来自采样。应在原定深化中输出事件边界峰、采样峰及二者差值。V1 将数值结果通知 /root/p01 及 /root，以上两处待复验。
