# 问题与研究结论独立复验

评审者 /root，未参与实现。源码提交 006ea998755442fbf19cf1ad8219c34e1734f888。从该提交的 Git 对象导出至新目录，运行 `OPENBLAS_NUM_THREADS=1 python -m unittest -q` 及 `python docs/reviews/literature_probe.py .`，并核查 V3 新的对照条件。

直接由参与者保存的逐次估计与 SciPy 正态分布函数独立计算。d=12、p=.02 的同一组 400 次抽样，只改变大误差界便从零漏报变为 364 次；这支持对阈值的敏感性，不能当作对所有重要性采样的定理。随机重排、缺臂以及未支持的极小间距已有回归测试。

在承诺的研究问题和资料范围内通过终审。 [复验输出](literature-final-output.txt)
