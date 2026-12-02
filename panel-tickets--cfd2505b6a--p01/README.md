# 入席机会

两个区各出一人，整届至多一位新人。可成团的名单有 AB、AD 和 BC。三张名单各给一次机会时，两位新人 C、D 的入选概率只有 1/3。只印 AD 和 BC 各一张，任一人都能得到 1/2。再加一张，最差个人的机会又会退回 1/3。

![左图给出一至十二张票的最优最低概率，偶数张均达二分之一。右图给出两张票时 A、B、C、D 的逐人对照。](evidence/opportunity.png)

## 自己验两张票

Python 3.10+，核心程序只用标准库。以下命令从项目根目录执行。

```sh
python panel.py
python panel.py examples/crossing.json --tickets 3
python panel.py examples/crossing.json -b 2 --json > my-book.json
python verify.py examples/crossing.json my-book.json
```

默认输出列出四种机制的逐人分数和可直接编号的票册。抽取一个均匀随机的编号即可选出整届。JSON 中四种机制的 `weights` 按顶层 `panels` 的顺序对应每组名单。`counts` 是各人的入选票数，除以各自 `denominator` 得边际概率。不同委员会等概率时，分母等于合格委员会数；其余三列的分母等于要求的票数。

替换 [四人名册](examples/crossing.json) 即可研究自己的问题。`title` 为案例名，`seats` 为席位数，`people` 每行给唯一 `id` 与标签列表 `tags`。`quotas` 每条给出 `all`、`min`、`max`，同时具有列出全部标签的人构成该组，上下限均包含端点。多条规则同时生效。空规则数组表示只限制席位数。标签按字符串精确匹配，名册中从未出现的标签会形成空组。

## 对照同一份名册

| 案例 | 改动 | 两张票时观察什么 |
|---|---|---|
| [交叉配额](examples/crossing.json) | 东西各一席，整届至多一位新人 | 均匀抽委员会的最低机会为 1/3，最优票册为 1/2 |
| [放宽上限](examples/relaxed.json) | 只将新人上限由一放宽至二 | CD 可以成团，委员会均匀抽取已能让人人获得 1/2 |
| [完全对称](examples/symmetric.json) | 删除全部配额 | 六种委员会等概率时每人 1/2，两张互补名单也可达到 |
| [结构性排除](examples/excluded.json) | 东西各一席，东区新人上限零 | C 不能进入任何合格团，最低值为零，仍存在可抽的票册 |
| [空可行集](examples/impossible.json) | 全团两席，同时要求东西各两席 | 返回 `infeasible`，所有人的概率均未定义 |

上表都以名册中的志愿者为分母。招募、是否报名、抽中后退出和替补流程均属于其他阶段。实验输入为自制，未使用居民资料。

## 如何求最优票册

设合格委员会有 M 个，印 B 张票，委员会 j 出现 xⱼ 次。逐一要求 xⱼ 为非负整数、所有票重合计 B。每人机会为包含此人的委员会票重之和除以 B。程序枚举所有无序票册，先最大化最低入选次数，同分时最小化逐人次数的平方和，仍同分则取按成员 ID 排序后首个票册。平方和减少对其余成员的偏斜；主目标可能对应多个不同票册。`maximin_books` 记录达到主目标的票册数量，包括平方和不同的方案。

四种机制共用同一可行委员会集合。

1. **委员会等概率**。给每个合格团一张票。这是与 B 无关的参照。
2. **均摊取整**。先各给 ⌊B/M⌋ 张，余票依名单 ID 顺序各补一张。改名可能改变同余票时的选择。
3. **单票修补**。用第二种机制为起点，尝试重写一张票。选择能让“最低次数，其次负平方和”提升最多的一步，直到无严格改进。相同改进沿委员会顺序选第一步。
4. **精确最优**。遍历所有 B 张票的多重组合，返回最优票重、全体成员边际及达到主目标的票册数。

席位数为 k、志愿者为 n 时，所有边际之和恰为 k，故最低边际至多 k/n。在四人交叉案例中，重复铺设 AD 和 BC 可以使最低入选次数达到 ⌊B/2⌋，与总席位给出的整数上界相等。这也解释了图上的锯齿。对任意名册，票数翻倍时，把原票册每张复印一次便可保住原机会。

### 测到多大范围

四个有标签成员有六个潜在配对。穷尽所有 63 种非空配对集合，每组跑 B=1、2、3、4。每个禁配对给它的两人一个共享标签并设该组上限一，因此每张配对图都能直接编码成配额。此样本对每个有标签的可行集合等权，属于机制压力测试。统计不能估算现实审议团的发生率。

- 252 组中精确票册的最低值有 72 组高于委员会等概率、62 组低于它，其余 118 组相等。
- 相邻张数的 189 次比较里出现 41 次下降。126 次倍增检验均符合复制论证。
- 单票修补有 13 组未达最优。例如第 15 号配对图允许 AB、AC、AD、BC。两张票从 AB、AC 开始，单换一张不能严格改善两项评分；同时改为 AD、BC 则最低值从零升到 1/2。
- 逐一穷尽 14,208 个有序票串复核 252 个最优最低值。每个票册另检查每条配额、票数及每人的边际总和。

固定张数与对每个合格团等概率是两个不同约束。委员会很多而 B 很少时，委员会等概率通常无法用 B 张票直接实施。合格团为空、有人永远不能入选、小票册暂时不能覆盖所有人，三种情形有不同含义。比较票册时同时看 `status`、`structural_zero` 以及 `optimal.least`。

### 计算与复现边界

候选团数为 C(n,k)，无序票册数为 C(M+B−1,B)。前者限制 100,000，后者限制 200,000。另限 B≤64，并用“票册数 × (B×k+n+M)”限制为 30,000,000，避免单次交互长等。超限以非零状态退出；这些是实现预算。校验器另用有序票串独立复核最优最低值，超过 200,000 个时仅确认票册合规和逐人计数。所有结论由整数和有理数得到，图中百分数为显示舍入。

```sh
python probe.py
python experiments.py --out reproduced
python verify.py examples/crossing.json evidence/two-tickets.json
# 仅重新画图需要 matplotlib。原始图可直接打开。
python plot.py --input reproduced/cases.jsonl --output reproduced/opportunity.png
```

[逐票证据](evidence/two-tickets.json) · [全部具名案例 JSONL](evidence/cases.jsonl) · [配对图原始 CSV](evidence/graphs.csv) · [实验汇总](evidence/summary.json) · [阶段日志](STAGES.md)

## 研究参照

2026-12-02 核对以下材料。本文实现与合成名册均独立编写。

- Flanigan 等研究配额下个人的条件入选概率，并比较公平分配目标。本实验采用相同的逐人观察单位，只报告固定印量下的最低边际，不做整个人口的代表率推断。[Nature 论文](https://www.nature.com/articles/s41586-021-03788-6)
- Flanigan、Kehne、Procaccia 直接研究等概率抽取预选委员会的透明抽签。本文沿用可公开展示的票册，保留逐张审计与有序穷举，实验范围限于可精确枚举的小实例。[Fair Sortition Made Transparent](https://papers.nips.cc/paper/2021/hash/d7b431b1a0cc5f032399870ff4710743-Abstract.html)
- 作者复现仓库分开保存名册、配额、分布和参照输出，并比较 LEGACY 与 LEXIMIN。本实验保存同名册下四种机制的票重；均摊基线为本项目定义，不能视作论文所用的 LEGACY。[复现库](https://github.com/pgoelz/citizensassemblies-replication)
- Sortition Foundation 的算法讲解先建立配额可行性，再优化委员会分布；其 Maximin、Leximin 和列生成说明了规模化实现的差异。本项目直接枚举，使用固定分母与平方和决胜，没有实现连续 Leximin。[算法说明](https://sortitionfoundation.github.io/sortition-algorithms/walkthrough/)

源码、原创名册、生成的数据及图采用 [MIT 许可](LICENSE)。
