# P01 · 问题与文献

独立评审甲 /root/review_a，未参与项目实现。评审对象为 create_batch 20261202-09cc1fc359 的 V1 提交 `f491df993a66eefaccb07e18b9bcd5dd1abbe24e`。从该提交逐个导出 Git 对象，在 Linux x86_64、Python 3.12.14 下运行。

六个配对区块的登记主问题可以回答。固定 n=128、k=4、q=893/1000 后，批量 32 的窗口对整次拒绝的差值区间为 −32.426 至 −22.415 ms，对全表为 −11.468 至 +0.327 ms，故两条基线同时胜出的判据未达到。100 项搜索关联、六块对尾部的信息有限；取极值作为中位数区间依赖独立同分布的差值，给出的 8 个同胜格只足以产生新假设。严谨抽样正确性与浮点耗时分别有证据。

我重跑 `python -B certify.py` 与 `python -B verify.py`，273 个精确参数组、8754 个形状概率、10 个固定种子频数诊断及两份复放全部通过。独立复算及论文例子见同目录 a-evidence.txt。

**应补的直接先例。** Arratia–DeSalvo 提供 PDC 的条件分解，Kelleher–O’Sullivan 比较升序／降序表示，Sage 的均匀抽样接口说明目标分布。更接近本题的是 DeSalvo 2016 §5.1，已明确按 1…k 的 DP 表补全整数分拆，还展示了 k=3、余量 6 的七个补全。V1 的参考谱系使读者难以区分已有混合算法与本项目的批量摊销实验。应补引 §5.1，以可复核的小例确认算法对应，保留原主结果，单独报告 exact 模式若干代表点的成本才可支撑精确工作流选择。 [DeSalvo §5.1](https://arxiv.org/html/1608.07922) · [原 PDC 文献](https://arxiv.org/abs/1110.3856) · [枚举文献](https://arxiv.org/abs/0909.2331) · [Sage 接口](https://doc.sagemath.org/html/en/reference/combinat/sage/combinat/partition.html)

**V1 判定**　主假设的负结果成立。问题 A01 为方法谱系和用户可据以选择的计时边界，待作者处理并复核。
