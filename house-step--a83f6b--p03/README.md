# 增额失席 · House Step

三组权重为 1、3、5。总席数从 4 增到 5，Hamilton 法给第一组的席数却从 1 降到 0。两个席数下的余数都互不相同。这是本次有界普查中按预定顺序出现的第一个反例。用下面的命令可以重放两次分配，也可以换入自己的权重。

```sh
python3 census.py case 1 3 5 4
```

| 总席数 | A、B、C 的整数商 | 余数分子（共同分母 9） | 得到余席 | Hamilton 结果 | Webster 结果 |
|---:|---|---|---|---|---|
| 4 | 0、1、2 | 4、3、2 | A | 1、1、2 | 1、1、2 |
| 5 | 0、1、2 | 5、6、7 | C、B | 0、2、3 | 1、2、2 |

扩容后 A 的配额从 4/9 增至 5/9，但是 B、C 的余数增长更快。两份余席归给 B、C，A 上一次拿到的那一席消失了。Webster 每轮把一席追加给当前优先值最大的组，之前分配的席位全部保留。这里 Webster 第五轮 B 和 C 的优先值相同，按组序给 B。本文的“严格”只修饰 Hamilton 的余数比较。[完整终端输出](evidence/example.txt)

## 普查结果

2026 年 12 月 1 日 UTC。固定三个正整数权重，按升序选取总和 8–50 的全部 3,561 个三元组，每个三元组考察 3→4 至 30→31 的 28 次转移。允许群体取得零席，同分时按 A、B、C 顺序。两种方法都使用精确整数比较。预注册的 H1、H2 在这个总体内均成立。[事前协议与最小性顺序](PROTOCOL.md)

| 分母 | 转移数 | Hamilton 有组失席 | Webster 有组失席 |
|---|---:|---:|---:|
| 每个整数三元组等权 | 99,708 | 2,990（3.00%） | 0 |
| 每个最简比例等权 | 83,104 | 2,603（3.13%） | 0 |

第一行中，严格的 66,225 次转移有 1,649 次失席。另有 16,097 次转移出现未跨过分配截线的相同余数，其中 521 次失席。其余 17,386 次转移有并列跨过分配截线，其中 820 次失席。全部失席的 55.15% 出现在完全没有相等余数的情形，超过 H2 预定的三分之一门槛。最小严格反例的总权重为 9，在 H1 的 25 上限内。最小截线并列反例为权重 1、4、4，从 3 席升至 4 席。这个例子在 3 席时三个余数均为 3/9，稳定平局裁决给 A 一席。[逐席数统计](evidence/v1/summary.json) · [四类首例证书](evidence/v1/first.json)

最简比例分母保留所有曾由原始格点表示的 2,968 个比例。若干比例可在此范围内按不同倍率出现，去重后每个比例拥有相同的 28 次转移。上述百分比是给定格点上的频率。改变权重上限、席数范围、抽样权重或并列规则，都可能改变频率。现实选举还可能规定最低席数，本实验仅覆盖所列模型。

## 重放与独立审核

在本目录中使用 Python 3.10 或更新版本，无第三方包、网络或 GPU。普查需一个新的输出目录，已有目录会保留原文件并返回退出码 2。

```sh
python3 census.py case 1 4 4 3 --json
python3 census.py census rerun
python3 verify.py rerun
python3 -B -m unittest -v
```

`case` 接受三个正整数权重和 0 至 10,000 的初始席数；输入顺序决定 A、B、C。分配证书列出整除商、余数、共同分母、平局类别、Webster 的逐席得主和最后一次优先值。完整普查的权重和席数范围固定于协议，输出三个文件。

- [transitions.csv.gz](evidence/v1/transitions.csv.gz) 为完整原始表。解压后每行前四列给出三权重及初始席数，H、W 前缀分别表示 Hamilton 和 Webster。分配以 A/B/C 顺序记载；两列 losers 的空值表示无人失席。
- [summary.json](evidence/v1/summary.json) 给出原始与去重分母、各并列类别和各初始总席数的计数。每一行转移以两个端点中最严重的平局级别归类，依次为 cutoff、other、strict。
- [first.json](evidence/v1/first.json) 按总权重、升序权重三元组、起始席数保存最小证书。any 与 strict 在本次普查指向同一例。

[生产程序](census.py) 将名额按整数余数排序并用交叉乘法逐步发放 Webster 席位。[独立算法核验器](verify.py) 另用三元组组合枚举生成输入。它枚举各组上下配额、从可行解中选平方误差总和最小的分配，并将所有可能的 Webster 席位优先值作为有理数一次排序。逐行重建了 99,708 个转移、两个分母、28 个分层和四份首例。Webster 的一般单调性也可直接从固定优先序的前缀性质推出。[审核输出](evidence/v1-audit.txt)

## 方法依据与阶段记录

- 美国人口普查局的 Hamilton 算例提供四组人口和 20 席的公开对照。程序复现两种方法的 4、6、2、8，本项目另检验相邻总席数下的变化。[Methods of Apportionment](https://www.census.gov/about/history/historical-censuses-and-surveys/census-programs-surveys/decennial-census/methods.html)
- H. Peyton Young 用三组实例解释 Hamilton 失席和 Webster 的单调性。这里给出可核验的整数证书，并将牵涉并列的案例单独计数。[Fairness in Apportionment，2004](https://www2.census.gov/about/history/historical-censuses-surveys/survey-census-history/decennial/fairness-in-apportionment-young.pdf#page=14)
- Janson 与 Linusson 在给定权重和假设下分析席数趋于无穷时的频率，并讨论有理权重的特殊性。本实验选择有理格点、有限席数和完整枚举，给出对应总体的准确分子和分母。[The probability of the Alabama paradox](https://arxiv.org/abs/1104.2137)

V0 风险为平局和整数精度。先以手算等权案例和公开四组案例完成 [精确计算核心](house.py)，四项断言通过。[V0 原始记录](evidence/v0.txt)

V1 加入完整穷举、可重放案例、原始数据与独立算法核验。七项单元测试涉及超大整数、缩放、零席、等权、非法权重和输出目录保护。V1 仍采用固定的 A、B、C 平局顺序，不能直接给出改用其他平局顺序后案例的稳定性。[测试记录](evidence/v1-tests.txt)

代码与合成数据由本项目原创；外部文献只作参照，全文与外部素材均未打包。使用 Python 标准库及 shell 运行实验，以事前协议组织研究、通过独立公式和单元测试复核。项目未单独增设授权条款，沿用仓库授权范围。
