# 问题与已有工作评审 · Lead Tail

评审任务 `/root/research_l`；未参与实现。受审 V1 提交 `5fd7c326865e8769522fa4243e7e81213fdab813`。数据 `evidence/study/curves.csv` SHA-256 `ad410ce967be83ea3bea9c4b52b3c213f7b92826990f98bb51840f22a53da8f5`。运行环境为本机 Linux x86_64、CPython 3.12.14。

## 来源、假设与贡献

核读了 1988 年期刊摘要、Chopra 等作者稿的导言和 Stockpyl 源码的 `lead_time_demand_distribution`。前两者已有随机交期下正态近似失准及服务目标改变结论的实例，第三项可按固定整数交期求离散需求和，零天返回零点质量。本例的贡献是给出两种具体同矩有界交期、逐点有理数 CDF 和可复算的反序与抽样差。作者对既有方法的归属准确。服务定义为独立补货窗口中所有需求都满足的概率，日需求独立同分布且独立于交期；没有以此估算实际供应商的连续运营绩效。[Eppen 与 Martin](https://doi.org/10.1287/mnsc.34.11.1380) · [Chopra 等](https://www.kellogg.northwestern.edu/faculty/chopra/htm/research/lead-timejuly31-2003.pdf) · [Stockpyl](https://stockpyl.readthedocs.io/en/stable/_modules/stockpyl/demand_source.html#DemandSource.lead_time_demand_distribution)

`c8a7cbc` 中的 PROTOCOL 已把主要目标固定在 95%、基线向上取整、精确差至少 5 个百分点，其他目标单列。协议与特例探针同一提交，先于通用引擎。在该构造中以精确计算回答存在性，模拟误差只检验数值一致性。

## 运行和反例

从 /tmp 运行本项目的 verify.sh，6 项测试通过，默认五份 CSV 与仓库版本一致。我另用 Python 的 `itertools.product((2,3), repeat=L)` 枚举每一条日需求路径，对和不大于 r 的路径加权 `P(L)/2**L`，不调用项目函数。得到下表。

| 交期 | P(S≤14) | P(S≤19) | 75% 最低点 | 95% 最低点 |
|---|---:|---:|---:|---:|
| A | 43/64 | 1 | 15 | 17 |
| B | 4/5 | 1117/1280 | 9 | 21 |

差 `163/1280` 等于 12.734375 个百分点。另从 example.json 复制 A 的交期表至 B，设 cycles=32、seeds=[12,13]，运行 `python3 -B leadtail.py same.json same-study`，五个目标的 exact_gap、mc_gap、mc_paired_se 全为零。改变供货分布可使预设门槛失效，我亲自打开的 `evidence/service.png` 也清晰显示结论受库存位置约束。

**判定**：主假设在声明范围内获得支持，L 通过。未发现需作者修正的文献或可证伪性问题。

## V3 独立复验

提交 `4ee5e5a4a503a0bfdb2bf7af403cb8d95c2e3838`，envelope.py SHA-256 `419d81d9321b50b4b4fa348a24e8461c295e3bdf56a9f5161af22d84bd448348`。核对 Bertsimas、Popescu 的矩约束概率界框架，本文处理整数有限支持上可枚举的特例。固定库存后服务是交期概率的线性函数，可行概率组成紧凸多面体。归一化和两个矩仅给出三个等式，极点至多三个正分量，极值见证的任意混合又能达到区间内任意值。文中“保证”是对给定支持、两个矩和已知独立日需求分布的保证。[矩约束优化论文](https://doi.org/10.1137/S1052623401399903)

重跑 verify.sh，9 项测试通过，两套新 CSV 及原始结果逐字相同。我另以 SciPy 1.17 的 `linprog(method="highs")` 求每个点的最小/最大服务值。给定日数 d，目标向量为 `sum(comb(d,k) for k in range(d+1) if 2*d+k<=r)/2**d`，横跨允许日期。等式矩阵的三行为 1、d、d²，右端取 (1,4,20)，概率下界为 0。共 124 个最优值与存档最大绝对差低于 1e-14。窄支持下 r=19 的两个见证恰是 B 和 A；r=20/21 的下界分别为 1187/1280 和 1243/1280，跨过 95%。宽支持下 r=27/28 的下界为 69931/73728 和 35213/36864，同样跨过 95%。V1 的两个具体供应商在一个库存点恰好达到窄支持全族的极值，扩大支持改变了保证服务所需的库存，构成实质深化。**V3 结论**：扩展在声明范围内获得支持，L 通过。
