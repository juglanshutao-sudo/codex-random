# Lead Tail · 交期分布如何改变再订货点

同样的日需求，两家供应商的交期均值都是 **4 天**、方差都是 **4 天²**。按矩正态近似得到同一再订货点 19 件。此时 A 的周期服务水平为 **100%**，B 为 **87.265625%**。如果目标是 95%，A 的最低库存是 17 件，B 则需要 21 件。若将目标改为 75%，所需库存的排序反转，A 需要 15 件，B 只需要 9 件。

![精确服务曲线与达到 95% 所需库存](evidence/service.png)

## 复现与更换输入

需要 Python 3.10+ 标准库，实测 CPython 3.12.14。复制本目录即可运行。

```sh
./verify.sh
python3 leadtail.py example.json my-study
cat my-study/policy.csv
```

命令接受两个参数，一个 JSON 输入文件与一个尚不存在的输出目录，输出目录的父目录须已存在。复制并编辑 [example.json](example.json) 可以换成自己的两个有限离散分布。日需求单位为整件，交期单位为整天，包括零。每行是“取值、正整数频次”，程序归一化为精确概率。两组使用同一日需求表。目标用字符串写，例如 `"0.95"` 或 `"19/20"`。每个不同整数种子产生一批指定数量的配对窗口。适用于较小、有限支持的计数表。

## 实验如何成立

假设各天需求相互独立、同分布，并独立于交期。每个周期起始有 r 件，在交期内没有其他到货，服务水平为交期需求总数 S 不超过 r 的概率。它衡量整段交期中满足全部需求的周期比例。系统没有跟踪连续运营中的在途订单、订单交叉、销售损失金额或按件满足率。

交期 L 的两组概率表分别为 A 的 2 天/6 天各半，以及 B 的 3 天占 4/5、8 天占 1/5。日需求 2 件或 3 件各半。按照全方差公式，E[S] = E[L]E[D]、Var(S) = E[L]Var(D) + Var(L)E[D]²，两组均有 E[S]=10、Var(S)=26。基线用这两个矩和同一个正态分位数向上取整。精确算法对每个给定的 L 逐日卷积，再按交期概率混合。分位数采用第一个达到阈值的整数，所有离散概率用有理数计算。

主假设预先要求两组在 95% 目标对应的相同基线再订货点至少相差 5 个百分点。精确差为 163/1280，即 12.734375 个百分点；16 个种子共 65,536 个配对周期的抽样差为 12.782288 个百分点，按独立种子计算的配对标准误为 0.133162 个百分点。主假设在这一对合成分布上获得支持。改变目标可使差距缩小或变号；它不支持将较长最大交期直接用作供应商排名。这两种交期均为有界分布。[预先记录的设计与反驳条件](PROTOCOL.md)

## 数据与诊断

| 文件 | 可以复算什么 |
|---|---|
| [policy.csv](evidence/study/policy.csv) | 各目标的正态策略、该策略的精确及模拟服务水平、精确分位数及其左侧服务值 |
| [comparison.csv](evidence/study/comparison.csv) | 两组自身基线下的差及配对标准误。自定义输入的矩不等时，两组基线库存可不同 |
| [curves.csv](evidence/study/curves.csv) | 每个整数库存的 PMF 与 CDF，包括零概率间隔 |
| [moments.csv](evidence/study/moments.csv) | 两组交期与交期需求的精确均值、方差 |
| [replicates.csv](evidence/study/replicates.csv) | 各种子、供应商、需求总数的原始模拟计数，可复算任意库存点的服务和组间差 |
| [V0 探查](spike.py) | 用二项式组合数直接验证主案例，每个整数库存点都与通用引擎对照 |

研究以已知分布为条件，未拟合供应商历史数据，未测量真实补货绩效。日需求自相关、交期与需求相关或存在多笔在途订单时应另建模型。核心开发与合成数据为本项目原创，未引入外部数据或复制第三方实现。标准库涵盖精确计算和模拟；可选的 Matplotlib 3.10.8 用于重画图，执行 `python3 plot.py evidence/study service.png`。图绘制后已打开检查。项目负责人为登记槽位 P01 的独立开发代理。

## 对照与差距

- Eppen 与 Martin 研究已知及待估分布下的安全库存。实际查阅其期刊摘要；本实验选用已知有限分布，使两个供应商的矩逐项相等，未实现预测参数的估计。[Management Science, 1988](https://doi.org/10.1287/mnsc.34.11.1380)
- Chopra 等在《The Effect of Lead Time Uncertainty on Safety Stocks》中对比正态近似与精确方法，并考察服务目标。实际阅读作者稿中有关正态随机和与适用域的部分。本实验换用同矩离散分布，提供反序目标和全部 CDF 数据，结论仅及登记场景。[作者稿](https://www.kellogg.northwestern.edu/faculty/chopra/htm/research/lead-timejuly31-2003.pdf)
- Stockpyl 的 DemandSource 支持固定整数交期下的离散和与零交期。实际查阅其源码中的 lead_time_demand_distribution，未执行该库。本实验另加离散交期混合与配对核验，未覆盖其网络仿真能力。[Stockpyl 源码文档](https://stockpyl.readthedocs.io/en/stable/_modules/stockpyl/demand_source.html#DemandSource.lead_time_demand_distribution)

[阶段、验证与审查进度](STAGES.md)
