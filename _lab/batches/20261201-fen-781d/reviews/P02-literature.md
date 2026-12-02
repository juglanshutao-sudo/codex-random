# P02 独立文献与假设复核

审阅者 /root/p11，快照 1a61dcbff88645c08d4289a536a7dda3434956b3，项目 waiting-room-length--fen--p02。阅读预注册、公式、仿真器与实验入口，并从独立的有理数枚举检查窗口均值。五项原测试通过。

Sigman 的离散更新讲义，第 1 节以车上乘客的位置建立 P(J=j)=P(H≥j)/E[H]，位置从 1 计数。项目对“严格下一班”的 +1/2 边界修正正确。[Discrete-time renewal processes](https://www.columbia.edu/~ks20/stochastic-I/stochastic-I-Discrete-Renewal.pdf)

Gallager 第 11 讲用更新奖励计算余寿时间平均值。此处的整数相位和有限调查关闭时限都由实验协议另外定义。二者可以分开复核。[Renewals, Strong Law and Rewards](https://ocw.mit.edu/courses/6-262-discrete-stochastic-processes-spring-2011/resources/lecture-11-renewals-strong-law-and-rewards/)

Sigman 与 Whitt 的离散 Palm 反演给出了从事件平稳到时间平稳的构造，适合解释跨越时间原点的长度加权周期。固定间隔分布即使具有周期性，均匀初相位仍保持平稳。[Marked Point Processes in Discrete Time](https://www.columbia.edu/~ww2040/Sigman-Whitt-MPP-JAP_090118.pdf)

独立计算遍历 (l,r,h)，其中位置 r=1…l，剩余时限 h=1…W，每格权重为 w(l)/(WΣlw(l))。全等待均值 17/2，W=16、64、256 的截短均值分别为 42051/15872、71955/15872、3547/512。前、后相对损失分别 92861/134912 和 805/4352，达到两项预设精确阈值。独立均匀选择到站时刻、有限观测窗和已知截断点是数值结论的条件。

**中等，需澄清理论措辞。** 预注册称无界母分布的 tail index 为 1.5。若该术语指常见的正则变差指数，此断言不成立。令 S(x)=P(L>x)，沿 x=4^j 有 S(2x)/S(x)=1，沿 x=2·4^j 有 1/8，所以不存在唯一极限。网格上生存函数（以及概率质量）确实按 4 的 3/2 次幂衰减，矩存在的临界阶亦为 3/2。建议保留原锁定内容并追加澄清或勘误。截断分布各矩有限，上述反例不改变模拟与精确结果。论文与讲义支持已知机制，三种合成班次的数值和阈值需由本研究自己的数据支持。
