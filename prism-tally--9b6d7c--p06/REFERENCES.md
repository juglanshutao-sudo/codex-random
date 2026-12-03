# 调查依据和实测对照

## Alabama Cooperative Extension · *Variable Radius or Prism Inventory*

第 15 章 pp. 87–89 专门指出现场对触界木不能靠肉眼随意交替计数，要求测胸径、点心至干心距离，再对真正触界的树选择计数政策。表 15.2 的八个点计数为 10、9、9、7、11、8、9、9，BAF 均为 10，答案 90 ft²/ac。我们直接抄录这一列用于测试，保留单点结果和分母；未将八点练习与后面另一组逐木卡混合。V0 复现了 90，并在增加一个已访空点时算得 80。V1 可为每株追溯入样政策，同时保留空点。这也给出可观察的需求依据，原书单独列出了未量测边界木、错误估算株数等现场问题。[原书，第 15 章、表 15.2](https://www.aces.edu/wp-content/uploads/2022/02/Chapter-15_FOR-2082_021622L-G.pdf)

## Clemson University Land-Grant Press · *How to Conduct a Timber Cruise*

“Working Through a Prism Cruise” 的量测例给出 BAF 10、胸径 10 in、实距 28 ft，临界距为 27.5 ft，因此排除。表 3 列出四株 Loblolly Pine 和一株 Slash Pine 的逐木胸径及展开系数。附带的真实教学算例沿用已明确的入样记录，五株汇算为 102.894 株/ac，和表 3 的 102.9 一致。正文第一个 10 in 算例写 16.0，其自身所列算式得到约 18.33。我们用表 3 各行和独立算式交叉检验，保留该处差异。[原文，图 4 与表 3](https://lgpress.clemson.edu/journal/how-to-conduct-a-timber-cruise/)

## USDA Forest Service · *The Forest Inventory and Analysis Database, Phase 2*

RMRS-GTR-245，第 2 章 “Expansion Factors” 的式 3–5 将树干直径、BAF 和子点数共同纳入展开。五点 BAF 10 例子给出 11.5 in 株贡献 2.773、5.2 in 株贡献 13.562 株/ac。本工具用 π/576，分别得到 2.77273、13.56113，逐株绝对差均低于 0.002；文献采用近似常数 0.005454。工具分别列出点内展开和全林分贡献，以便发现漏除或多除一次点数的错误。FIA 还有整套设计、非响应和总体推断权重，本项目只复用这两个等权展开算例。[原手册，第二章](https://www.fs.usda.gov/rm/pubs/rmrs_gtr245.pdf#page=19)

## 数据来源与改善量化

`examples/clemson_*.csv` 是以上公开表 3 中参与此计算的字段，`examples/alabama_counts.csv` 来自原书表 15.2。`examples/points.csv` 和 `trees.csv` 是自拟三点训练资料，同时覆盖两种 BAF、坡距、现场判定和空点。通过对自拟卡做一次一个变量的改动，实际测得漏掉空点会把林分断面积从 18.33333 抬高至 27.5（+50%），用坡距 34.375 ft 直接比较 27.5 ft 则会把半株误排为零。这是可复算的输入反例，未测量真实人员作业速度或错误发生率。[逐项改动与输出](evidence/scenarios.csv)

## 从分株测距到复测优先顺序

两份推广资料都要求量测有争议树的中心距离，并按 DBH 决定相应的临界半径。FIA 的展开式表明，同一断面积权重下，小径木入样变化会引起更大的株数变化。本项目把这两个环节连在一起：固定用户指定的水平距误差区间，为每株计算全林分 ft²/ac 与株/ac 的最大摆幅。输入的误差半宽与排序规则由本工具提供，三个参照均未给出示例半宽的测量精度保证。[Alabama 第 15 章](https://www.aces.edu/wp-content/uploads/2022/02/Chapter-15_FOR-2082_021622L-G.pdf) · [Clemson 图 4](https://lgpress.clemson.edu/journal/how-to-conduct-a-timber-cruise/) · [FIA 展开式](https://www.fs.usda.gov/rm/pubs/rmrs_gtr245.pdf#page=19)
