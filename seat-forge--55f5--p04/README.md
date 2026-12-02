# SeatForge · 学位分配中的一次改报

<!-- batch-55f5-release -->
**V3 已验收。** 主效应为 4.14 个百分点，未达预注册的 10 点阈值；93,100 份小市场报告与完整前沿一致。[已复验源码 cd9dd16](https://github.com/juglanshutao-sudo/codex-random/tree/cd9dd1654660596c57aee716a8af43d109f03aa3/seat-forge--55f5--p04) · [methods 审查](../_lab/batches/20261201-55f5acddbf/reviews/P04-methods.md) · [replica 审查](../_lab/batches/20261201-55f5acddbf/reviews/P04-replica.md) · [scholar 审查](../_lab/batches/20261201-55f5acddbf/reviews/P04-scholar.md) · [批次交付报告](../_lab/batches/20261201-55f5acddbf/report.md)
<!-- /batch-55f5-release -->

同一批学生、相同的学校优先序，只改一名学生志愿表中的一对相邻学校，谁能得到自己更喜欢的学位？SeatForge 对照运行 Boston 即时接受机制（IA）与学生提议的延迟接受机制（DA），用学生的**原始偏好**判断改报是否获益。研究测量个人可获益的机会；所有学校、学生和志愿均为合成数据。

**主要假设未达到预设门槛。** 在学位总数等于学生数的 30 对市场中，首选集中使 Boston 可获益者占有资格学生的比例平均增加 **4.14 个百分点**。预注册门槛是 10 个百分点。按市场配对重抽的 95% 百分位区间为 1.39–6.80 个百分点，18 对上升、9 对持平、3 对下降。每人最多计一次，至少填写两所学校才有交换资格。[预注册](docs/preregistration.md) · [逐市场原始记录](evidence/panel.jsonl)

## 运行一个市场

需要 Python 3.10 或更新版，仅使用标准库。在本目录执行以下命令。

```sh
python seatforge.py examples/crossing.json
python -m unittest discover -s tests -v
python study.py --out /tmp/seatforge-reproduction
cmp evidence/summary.json /tmp/seatforge-reproduction/summary.json
cmp evidence/panel.jsonl /tmp/seatforge-reproduction/panel.jsonl
cmp evidence/exhaustive.jsonl.gz /tmp/seatforge-reproduction/exhaustive.jsonl.gz
```

将示例 JSON 替换为自己的匿名市场。文件的三个映射分别为学生编号到志愿列表、学校编号到非负整数学位数、学校编号到完整学生优先序。志愿和优先序都是从高到低的严格排序。空志愿、零容量以及无人获得学位均可表示。一个学生可以不填某所学校，所有已填学校都优于未匹配。重复字段、并列或遗漏的优先序、未知编号、负容量会产生输入错误。[示例输入](examples/crossing.json)

程序向标准输出写入两份 JSON 报告。各报告含最终分配、阻挡对、已匹配名次直方图、未匹配数及每项获益改报。示例中，Bao 的真实顺序是 North、South。Boston 在第一轮把两所学校的最后一个学位分别给 Ada 和 Cleo，Bao 落选。将 South 提前一位后，Bao 赢得该席，真实名次从 3（未匹配）变成 2。在 DA 中 Bao 无需改报即可凭优先序获得 South。同一个阻挡对只计一次，即使该生优先于多名在校者。[完整输出](evidence/witness.json) · [手算过程](docs/witness.md)

## 研究设计

每个种子生成 24 名学生、六所学校、长度在 1–6 间均匀分布的严格志愿，以及独立学校优先序。每个学生有一份随机完整顺序。集中情形中，以 0.75 的概率将学校 S0 移至第一位；两种情形再用相同列表长度截断。独立复算显示，720 条配对志愿中有 455 条改变首选，236 条改变可接受学校集合，这项干预测量的是整套偏好生成变化。每校 4 席为主分析，每校 3 席为事先指定的敏感性分析。两个机制用完全相同的市场输入。每次反事实只调整一人的报告，其他人的报告始终真实。

若某学生更喜欢某所已填学校，且该校有空位或录取了优先序较低者，该学生与学校构成阻挡对。首选率、未匹配率的分母为全体学生。获益率的分母为可交换学生或实际枚举的全部改报，二者在结果中分别列示。已匹配平均名次仅覆盖有学位者；若计算全体平均，未匹配按该生志愿表长度加一计。名次的算术平均依赖这个约定，不能解释为效用或家庭福利的货币价值。[设计与所有权](docs/design.md)

## 观测结果

每行有 30 个市场、720 条学生观测、594 名可交换学生、1,789 次逐人改报、2,509 条可接受学生–学校边。表中的人数和报告数是跨市场合计；主估计量则让每对市场权重相同。

| 每校席位 | 首选需求 | 机制 | 获益学生 / 594 | 获益改报 / 1,789 | 有阻挡市场 / 30 | 阻挡对 | 首选 / 720 | 未匹配 / 720 | 匹配者均值 | 全体名次均值 |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | 分散 | IA | 42 | 47 | 27 | 75 | 589 | 42 | 1.23 | 1.34 |
| 4 | 分散 | DA | 0 | 0 | 0 | 0 | 508 | 43 | 1.31 | 1.38 |
| 4 | 集中 | IA | 68 | 84 | 22 | 49 | 267 | 100 | 1.66 | 1.77 |
| 4 | 集中 | DA | 0 | 0 | 0 | 0 | 239 | 98 | 1.72 | 1.78 |
| 3 | 分散 | IA | 105 | 116 | 30 | 263 | 481 | 182 | 1.15 | 1.98 |
| 3 | 分散 | DA | 0 | 0 | 0 | 0 | 273 | 182 | 1.83 | 2.21 |
| 3 | 集中 | IA | 162 | 213 | 30 | 200 | 235 | 183 | 1.73 | 2.19 |
| 3 | 集中 | DA | 0 | 0 | 0 | 0 | 167 | 187 | 2.09 | 2.33 |

学位短缺时，Boston 获益者比例的配对差为 **9.46 个百分点**（区间 6.37–12.72）。在每校四席的面板中，集中情形下获益学生增多，阻挡对总数却从 75 降至 49，两项诊断衡量不同现象。DA 在全部 120 个模拟市场没有阻挡对，也没有观测到获益交换。Boston 在每个市场获得首选的人数均至少与 DA 持平。所有六个名次的计数、每名获益者、分配及每对市场的效应均已保留。[汇总](evidence/summary.json) · [原始记录](evidence/panel.jsonl)

穷举部分固定三名学生、两所单席学校，遍历每人五种严格部分志愿（含空列表）与每校六种完全优先序，得到 4,500 个不同市场。两种机制各检验 5,400 次交换。Boston 在 432 个市场产生不稳定分配，在 576 个市场存在获益交换。DA 两项计数均为零。独立枚举所有可行分配并筛选稳定分配后，DA 在每个市场对每个学生都至少与任何其他稳定分配一样好。两种机制都通过容量与可接受性检查。[穷举原始逐行记录，gzip](evidence/exhaustive.jsonl.gz)

## 完整单人改报能带来多少额外机会？

独立复核发现一个相邻检查漏掉的实例。学生 1 的真实顺序是学校 2、1、0，前两所学校都没有学位。他在 Boston 中原本落选，两种相邻交换都无效，但将第三志愿 0 移到第一位就能拿到该校的唯一学位。用下列命令可以重放这次改报，或列出该市场每个人在 Boston 下能获得的每所学校。

```sh
python -B seatforge.py examples/missed-adjacent.json --replay 1 '["0","2","1"]'
python -B seatforge.py examples/missed-adjacent.json --frontier
python -B frontier_study.py --out /tmp/seatforge-frontier
cmp evidence/frontier-summary.json /tmp/seatforge-frontier/frontier-summary.json
cmp evidence/frontier-panel.jsonl.gz /tmp/seatforge-frontier/frontier-panel.jsonl.gz
cmp evidence/frontier-oracle.jsonl.gz /tmp/seatforge-frontier/frontier-oracle.jsonl.gz
```

`--replay` 接受任意一名学生对自己可接受学校的重新排序或截短，返回两个机制的真实与反事实名次。`--frontier` 固定其他学生的真实报告，对每所学校计数：多少首选该校的人优先于当前学生？只要这个数小于容量，该生把学校填在第一位就能获得学位。达到容量时，更高优先者会在第一轮占满所有席位。这个条件覆盖所有学校，含未列入真实志愿的学校。最佳结果只在真实可接受学校和未匹配之间比较，空表总能得到未匹配。输出同时附上能获得该最佳结果的具体报告。[证明与复杂度](docs/frontier-design.md) · [复核见证的改报输出](evidence/missed-adjacent.json)

| 每校席位 | 首选需求 | 相邻交换获益 | 全部报告可获益 | 被相邻检查漏掉 |
|---:|---|---:|---:|---:|
| 4 | 分散 | 42 | 52 | 10 |
| 4 | 集中 | 68 | 69 | 1 |
| 3 | 分散 | 105 | 141 | 36 |
| 3 | 集中 | 162 | 164 | 2 |

每行分母均为 594 条至少填写两校的学生观测。全报告可获益的 426 条观测中，相邻检查漏掉 49 条（11.5%）。只最大化真实序位的完整报告指标下，集中需求带来的配对差为每校四席 **+2.59** 个百分点、三席 **+3.72** 个百分点。它们是另列的敏感性分析。预注册主要结果仍为相邻改报的 +4.14 个百分点，未达 10 个百分点门槛。[完整报告结论与分母](evidence/frontier-summary.json) · [逐学生校验证据](evidence/frontier-panel.jsonl.gz)

另一个按申请轮次和优先序贪心分配的 Boston 模拟器逐一运行所有学校上的严格部分报告，含空表、删去任意学校、加入真实表外学校和全部重排。4,500 个穷举市场共检验 67,500 份报告，400 个复核流市场共检验 25,600 份。15,100 条学生观测的可达学校集合、最佳可接受结果和证书均吻合。对原面板的 2,880 条观测还逐一重放了最佳报告。允许一名学生预知其他全部报告，仍然只衡量理论可达性。[小市场逐行交叉校验](evidence/frontier-oracle.jsonl.gz)

## 与参考工作的距离

- Gale 和 Shapley（1962）给出有容量的延迟接受及提议方最优性。SeatForge 对有限小市场逐个检查稳定配置，未重做对任意规模的证明。[College Admissions and the Stability of Marriage](https://doi.org/10.1080/00029890.1962.11989827)
- Abdulkadiroğlu 和 Sönmez（2003）比较真实学区机制并讨论优先序、策略与公平。本实验实现固定严格优先序下的两个基础机制，学区地理、保留名额及政策变体都在模型之外。[School Choice: A Mechanism Design Approach](https://www.tayfunsonmez.net/wp-content/uploads/2013/10/AbdulkadirogluSonmez-AER2003.pdf)
- Pathak 和 Sönmez（2008）刻画不同成熟度参与者的 Boston 均衡。这里让其他人的报告保持真实，并知道完整市场后才枚举一人的改报；比例无法推出家庭实际行为、信息水平或多人均衡结果。[Leveling the Playing Field](https://economics.mit.edu/sites/default/files/publications/aer.98.4.1636.pdf)

运行一次市场的相邻交换诊断需要每种机制执行一次真实分配，再为每种允许的交换执行一次。适合教学、合成研究与小规模规则核验。仅在固定模拟生成器上重抽种子，区间不能外推至真实学区。穷举规模限于文中列出的市场类型。

## 来源与许可

项目代码、测试、示例与合成数据均由本项目原创，无外部数据集、复制的论文代码或第三方运行依赖。参考论文与期刊保有各自权利。项目源码和合成研究材料按 [MIT 许可证](LICENSE) 提供。[研究阅读记录](docs/sources.md) · [阶段日志](docs/stages.md)
