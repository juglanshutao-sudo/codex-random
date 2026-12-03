# 抄本枝谱 · Witness Bough

[V3 独立复验与冻结版本](REVIEW.md)

校勘者手中有五份记述渡口的抄本。A、B 都写“埠”，A、C 却都写“客”。哪种分组可以用最少的异文变化来解释？把见证按列、异文按行录成 CSV，运行一次即可查看全部平分树、它们各自多花了一步的字词，以及删去一处后仍能保留的分支。

从本目录运行，Python 3.10+，只用标准库。已在 Linux、CPython 3.12.14 实测。首份[演示报告](demo/river-ferry.txt)可以直接阅读。

```sh
python3 bough.py examples/river-ferry.csv
python3 bough.py examples/river-ferry.csv -f newick > ferry.nwk
python3 bough.py examples/river-ferry.csv -f json > ferry.json
python3 bough.py - < examples/crossed.csv
```

**读懂渡口样本。** 15 棵候选里有两棵同为 7 步。第一棵要用两步解释“客 / 人”，另一棵要用两步解释“埠 / 津”。两棵都把 D、E 与 A、B、C 分开。这个分割在最优树中为 2/2，是严格共识。分别删除渡口或行人的词形后，最低都降为 5 步，留下的那棵树恰好相反。删除全缺的“残尾”一行仍为 7 步。可在[两棵 Newick 树](demo/river-ferry.nwk)或[完整候选及逐位分数](demo/river-ferry.json)中复查。程序把所有字母按代号排序，Newick 中最外层三个分支仅用于书写无根树。

## 在一棵树上定位异文变化

```sh
python3 bough.py examples/river-ferry.csv --tree T003 --site '02 行人'
python3 bough.py examples/river-ferry.csv --tree T003 --site '05 更次' --limit 1 -f json
python3 bough.py examples/river-ferry.csv --tree T003 --site '07 残尾' -f json
```

同一棵 T003 上，“行人”恰有两套最简的两步解释。第一套在通往 A、C 的两条末端边改变；第二套在通往 B 的末端边和通往 D、E 二本一侧的内部边改变。可把每套方案相邻两端的赋值一一比较，数回这两步。[文字复算表](demo/T003-traveller.txt) · [结构化方案](demo/T003-traveller.json)

W 节点注明见证与实际所见，I 节点为该棵无根树的内部接点。节点可取状态列出该点在任一最简方案中出现过的读法。每条边的分子计所有发生变化的最简完整赋值，分母计该位点和该树的所有最简赋值。可用 `--limit N` 指定打印的完整方案数，默认三个。这项限制只影响展示。计数也包含缺文、歧义末端的不同补法。一个节点的可取状态可能与另一节点相关，复验时应选同一份完整方案。

在“更次”上，B 所见 `?`，C 所见 `初|再`，在此模型最简方案中都取“初”，共一步。对于“残尾”，五本悉缺，任意同一个未知读法均可达到零步，JSON 的具体赋值数为 null，只计一种相等模式。原观察记录原样留在各 W 节点。[歧义和缺文](demo/T003-watch.json) · [全缺位点](demo/T003-missing.json)

重建按边将树分成两半，分别求每个端点读法的最小变化数与赋值数；等成本的互斥选择相加，独立子树的方案数相乘。两端相同的最优方案数从总数减去，即得该边改变的方案数。程序同时用 Fitch 递推复核得分。这里的数字刻画给定无根拓扑上的各种可能解释；认定历史抄写方向或祖本原文还需外部证据。

## 输入与解释

```csv
site,A,B,C,D
渡口,浦,浦,津,津
灯色,白,青,白,青
```

- UTF-8 CSV，首格为 `site`。允许 BOM 和标准 CSV 引号。3–7 列见证，至少一行位点。见证代号与位点名各自唯一；前后空格会去掉。代号含单引号时会在 Newick 中双写转义。
- 普通文本为确知的一种读法。`浦|津` 表示两者择一；`?` 表示该位置缺文，可取本位点任意已出现的读法。若全本悉缺，该行在任意候选上计零。可用普通标签 `∅` 表示可判定的省文，它算作一种读法。空格、空字段或 `浦|?` 会指出出错的位点与见证。字符 `|` 在单元格内保留给歧义分隔。
- 每个位点独立，任意不同读法之间变动一次代价为 1。校勘者应事先对齐同源位置并确定分词、同义归并和省文口径。一个位置的两个备选读法表示一个尚待判定的状态。
- 分割频数的分母是全体最优拓扑数。分子等于分母时才进入严格共识。逐位分差比较所有含该边树与所有不含该边树在一个位点上的最低分，正数说明该位点单独有利于此边，负数说明相冲。联合分支的最优性要看对每棵树累加以后的分数。频数不能估计历史真实性或借抄概率。
- 每次只删一个位点。避免把分数下降误解为分支更稳定，应同时看删位前后最优树集合与严格共识。JSON 的 `lost` / `gained` 给出该次删位后消失或新增的严格共识分割；`trees` 列全体重评赢家。删掉唯一位点时，剩余证据为空，所有拓扑同为零步。

## 结果怎样复算

1. 从三叶星形出发，把下一叶插到已有的每一条边上。反向去掉该叶并压缩度为二的节点，能唯一还原上一棵树和被选边。于是带标签的 3–7 叶无根二叉树分别有 1、3、15、105 和 945 棵。每条内部边同时切出互补的两组，取较小一边，等大时取字典序较前的一边，作为分割键。树的完整分割集合决定其编号。
2. 在指定末端边上暂设计算根，每个叶子携带读法的位集合。孩子有交集就取交集，无交集时取并集并加一步。这个 Fitch 递推给出每个字符的最少变化；对所有位点求和后保留所有最小值。逐位删减从**每一棵候选树**的总分减去该位点贡献，再次找最小值。
3. JSON 依次给出原始单元格、状态表、分割、删位结果和全候选树。数组 `site_costs`、`site_margins` 的顺序等于 `sites` 顺序。未出现于任何原始最优树的分割仍有 ID 用于解释删位输出，其 `site_margins` 为 null。候选树编号可在相同见证集合的多次实验间对应；输入指纹采用原 CSV 的 SHA-256。

这两项计算均可反查。四叶手算例的候选成本分别为 3、3、4；其两棵最优树的内部边相冲，[四叶结果](demo/crossed.json)保留空的严格共识。人工样本的[构造与许可](examples/README.md)、[三项参照与需求依据](evidence/references.md)、[V0 预判](evidence/V0-plan.md)和[阶段记录](evidence/stages.md)均随项目保存。工具输出可供编校者逐处回到原材料作判断；允许交叉抄录的网络、年代约束与真实祖本均不能从这里的无根成本单独确定。

## 验证

```sh
python3 -B evidence/probe.py
python3 -B -m unittest -v
python3 -B bough.py examples/river-ferry.csv | diff - demo/river-ferry.txt
python3 -B bough.py examples/river-ferry.csv -f json | diff - demo/river-ferry.json
python3 -B bough.py examples/river-ferry.csv -f newick | diff - demo/river-ferry.nwk
```

固定样本的原始结果见 [V0 计分核对](evidence/V0-result.txt)和 [V1 测试记录](evidence/V1-tests.txt)。测试把四叶的缺文完成方式、内部点状态直接穷举；五叶独立列出全部 15 种“双樱桃”组合，在 64 组确定的多状态输入上比较全部分数。其余校验覆盖标准 CSV、Newick 转义、位点顺序互换、确切省文及删除后原落败树进入赢家集合。

V3 的四叶赋值穷举覆盖 768 个情形，五叶样本另有 105 个树与位点组合。[V2 验证](evidence/V2-tests.txt) · [V3 验证](evidence/V3-tests.txt) · [独立 V1 审查](../_lab/batches/20261202-b2cfc3913f/reviews/systems/P15.md)

项目编号为 20261202-b2cfc3913f-P15，类别 F，目录 witness-bough--b2cf--p15，负责人 /root/p15。本版为 V3，终审结果见页首链接。
