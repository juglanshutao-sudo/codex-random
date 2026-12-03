# 问题与研究结论独立复验

评审者 /root，未参与实现。源码提交 b44cd518f28db221fd06dd3d4a7fbe489c1d3951。从该提交的 Git 对象导出至新目录，运行 `OPENBLAS_NUM_THREADS=1 python -m unittest -q` 及 `python docs/reviews/literature_probe.py .`，并核查 V3 新的对照条件。

从额外种子 823 的完整对照取幅值，每个时间帧实际定位差异。去掉两个声包，原差值数组完全不变；固定桥时变化帧从 15–17 移到 18–20，去掉桥时全零。原条件中的可辨识性来自桥中央标记。该结论对宣称的有限信号模型成立。

在承诺的研究问题和资料范围内通过终审。 [复验输出](literature-final-output.txt)
