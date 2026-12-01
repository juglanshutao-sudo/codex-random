# ParcelVote · 排序票转移审计

把社群的匿名排序票保存为本地 JSON，即可逐轮核对单席即时淘汰表决。当并列末位会改变胜者时，ParcelVote 提供每个合法淘汰选择的转移记录。需要 Python 3.10 或更高版本，只使用标准库。

```sh
python3 parcel_vote.py count examples/published.json -o audit.json
python3 parcel_vote.py verify examples/published.json audit.json
python3 parcel_vote.py explain examples/published.json audit.json
python3 parcel_vote.py count examples/garden.json --max-states 2 -o partial.json
python3 parcel_vote.py verify examples/garden.json partial.json
```

发布示例的首轮 A 得 4、B 和 C 各得 3。先淘汰 B，A 得 6 票胜出。先淘汰 C，B 得 6 票胜出。花园示例使用分数权重，有一张权重 1/3 的空白票。若淘汰 Ash，半票转给 Elm，半票进入耗尽栏，Elm 以 2 对 1 获胜。若淘汰 Oak，则 Ash 以 2 对 3/2 获胜。

打开[双胜者的逐轮解释](evidence/published.txt)或[预算有限时的报告](evidence/partial.txt)。`explain` 在核验证书后，为每个已证实的胜者给出一条完整路径。合并节点按到达该节点的淘汰顺序数累计，即使两种先后顺序到达同一集合，路径数也保留。不同胜者的路径数取决于表决规则和可选分支；工具没有定义随机平票策略，因此这些数值不表示获胜概率。部分报告还给出终止在未展开边界的前缀数，与已完成路径数分别报告。

## 复算一份公开的组织选票

PrefLib ERS Set 22 提供三位匿名候选人的 68 票，包含七种严格排序。按本工具的规则，首轮分别有 31、3、34 票。34 恰为半数，计票继续。候选人 2 的三票全数转给候选人 3，后者以 37 对 31 胜出。原数据集合含各类组织在不同制度下的表决及抽样记录，本次结果仅对应这份记录和本页定义的单席规则。[输入](examples/ers22.json) · [逐轮证书](evidence/ers22.audit.json) · [复算输出](evidence/ers22.txt)

```sh
python3 parcel_vote.py explain examples/ers22.json evidence/ers22.audit.json
```

数据由 Electoral Reform Society 收集，Nicolaus Tideman 捐赠，PrefLib 分发。2026-12-01 将 00007-00000022.soi 的七组计数与排序转换为 JSON，保留原候选人名称与权重。上游记录于 2013-08-17 发布，2022-09-16 修改。[数据集来源](https://preflib.github.io/PrefLib-Jekyll/dataset/00007) · [原始记录](https://raw.githubusercontent.com/PrefLib/PrefLib-Data/main/datasets/00007%20-%20ers/00007-00000022.soi) · [上游仓库许可证副本](examples/PrefLib-LICENSE)

## 表决规则与输入

输入包含有序的候选人名称数组 `candidates` 和数组 `ballots`。每行有 `weight` 与 `rank`，如 `{"weight":"3/2","rank":["Elm","Ash"]}`。权重接受正整数或以字符串书写的正整数、分数，每个分子、分母至多 18 位。候选人名称区分大小写，限 64 个可打印字符，无首尾空白。每张票可列任意多个不同候选人，空列表立即耗尽。组内重复排序的权重可合并，未知或重复人选、平级、浮点数和重复 JSON 键报错。

每轮每票计给仍在场者中排序最前的人。分母为本轮有效权重之和，过半立即当选。未过半且有效权重大于零时，逐一尝试淘汰每位并列末位者，各进入独立分支。零有效权重意味着无人当选。输入上限为 32 人、20,000 行、8 MiB，共同分母最多 512 位二进制。分支搜索默认处理 4,096 个不同在场集合，可通过参数指定 1 到 16,384 个。每个集合在报告中只占一个节点。

## 读证书

`root` 是初始节点。每节点记录每名在场者的精确票数、有效票重、累计耗尽及各淘汰边。`drop` 给出淘汰者，`child` 指向下一节点，`transfers` 按目的地合并该淘汰者的票重。目的地 null 表示新增耗尽。节点键是十六进制在场位图，最低位对应输入的首位候选人。`confirmed` 表示已有完整路径证实的可能胜者集合。`possible_upper` 还包含所有尚未展开节点里的在场者。只有 `complete` 为 true 时，`confirmed` 是精确集合。`no_active_terminal` 标示已经找到零有效票的终点。原文件的 SHA-256 将证书绑定到输入原始字节。

`count` 完整返回 0，部分搜索生成可复核的文件并返回 3。输入或校验错误返回 2。`verify` 校验成功返回 0，并在文本中报告是否完整。校验器对每个可达节点从原始分数票独立重算票数、转移、边和终点。工具适合事先约定这些规则的社区表决；多席 STV、选民身份、辖区规则和纸票抽查均需另外处理。

## 来源与证据

2026-12-01 查阅了以下资料。Apache STeVe 公开描述了社群组织收取排序票并复算封闭投票的流程。RCVRC 发布指南建议公开逐轮结果并检查总数。我们据此推断社群组织者可从能随结果分发的离线复算文件获益。公开资料没有测量本工具的实际使用需求。[Apache STeVe](https://steve.apache.org/) · [RCVRC 发布指南](https://www.rcvresources.org/blog-post/2024-best-practices-for-releasing-rcv-election-results)

| 参照与查看内容 | 本项目落实的能力与边界 |
| --- | --- |
| [RCTab 2.1 文档介绍](https://www.rcvresources.org/rctab-v210) | 使用配置明确的排名规则，输出逐轮明细。仅接受本页的规范化 JSON。 |
| [纽约市选举委员会正式逐轮表](https://www.vote.nyc/sites/default/files/pdf/election_results/2025/20250624Primary%20Election/rcv/026914_1.html) | 表内分别列转移和不再活跃的票，证书也分别计量。本工具每轮只淘汰一人。 |
| [Wang 等，AAAI 2019，图 1 与 DFS 描述](https://cdn.aaai.org/ojs/4053/4053-13-7112-1-10-20190704.pdf) | 发布示例按图 1 转录四组数字，作为可核对的对照；程序保存每个合法分支并合并相同在场集合。 |

代码、花园票组和测试由本项目编写。图 1 只转录数值作为引文，没有复制图像。工具使用 Python、unittest 和 shell 开发验证，资料通过网页查阅。负责人为 /root/p13，登记号为 20261201-5abd1a-P13。


## 运行检验

```sh
python3 tests/probe.py
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
python3 ../_lab/batches/20261201-5abd1a/reviews/p13-oracle.py parcel_vote.py
```

项目测试枚举固定优先级次序，对照 96 个随机小票组的所有可能胜者，覆盖文件保留、篡改、状态合并、耗尽与未完成边界。每种合法的淘汰序列都能按该序列给平票者排出固定优先级，因此小规模穷举可作交叉检验。独立评审另用离散票展开方式生成并比较 400 组样本、1200 份有限搜索证书和 400 次篡改。评审提出的三项问题已在 V2 修复并复验，V3 的路径数和解释也经独立复验。[V0–V3 记录](evidence/iterations.md) · [独立审查](../_lab/batches/20261201-5abd1a/reviews/p13-product.md)

输入文件哈希可发现字节变化，校验器核对的是给定匿名票组与计票规则的对应关系。原始选票是否齐全、表决授权、纸票真实性等问题需要额外证据。命令行可在 Linux 上离线使用；本次环境为 Python 3.12.14。
