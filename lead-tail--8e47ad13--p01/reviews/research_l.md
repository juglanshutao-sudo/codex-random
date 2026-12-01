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
