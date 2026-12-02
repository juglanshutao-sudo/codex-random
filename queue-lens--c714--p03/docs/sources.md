# 来源与使用边界

查阅日期为 2026-12-01。下列原始资料提供模型、校准量和教学场景。文献讨论从顾客记录推断长期状态这一实际分析问题；本研究的需求定位是队列测量教学与模拟校验，未做市场调查。

| 参照 | 本研究使用的能力或结论 | 本项目补足的环节 |
| --- | --- | --- |
| [Wolff, Poisson Arrivals See Time Averages, 1982](https://www2.isye.gatech.edu/~spyros/courses/IE7201/Fall-13/PASTA-proof.pdf) | Theorem 1 把非预知未来的假设与长期到达/时间比例联系起来。 | 保留每次有限轨迹的配对差，避免把有限样本误差误读成定理失效。 |
| [Southampton 课程笔记，§3.5，习题 3.7](https://www.personal.soton.ac.uk/~aa1w07/v13.pdf) | Theorem 3.6 讨论顾客看到的状态，定期到达的手算例提供负对照。 | 以同一事件记录重算两个分母，允许自选分析窗口和输入记录。 |
| [Gideon Weiss, Scheduling and Control of Queueing Networks, §§1.2–1.3](https://assets.cambridge.org/97811084/15323/excerpt/9781108415323_excerpt.pdf) | FCFS 递推给出出队时间，Example 1.2 给出稳定 M/M/1 的几何分布和适用负载。 | 导出各状态原始停留时长和到达次数，可逐格校准直方图。 |

参照材料版权归作者或出版方。仓库仅链接并自行概述相关知识，不收录其文字、图片、数据或实现。研究 CSV、合成负载、程序和分析由本项目生成。本研究只处理单服务台、无优先级、无丢弃、从空系统开始的记录。到达采样所见人数和真实等待时长是不同指标。

项目原创代码、文档、合成数据和结果图按项目 [MIT 许可证](../LICENSE) 发布，可保留版权声明再分发。实现与核验使用 Python 标准库、unittest、Matplotlib 和 verification-before-completion 工作流程。
