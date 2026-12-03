# 室友偏好修订谱

四人 A、B、C 依次把下一位列为首选，把 D 放在最后。三种配对都会有人想离开现有搭档并与另一人互选。只要让 B 在自己的排序中把 A 与 C 对调，A–B、C–D 就稳定了。本实验计算这样的最小相邻交换次数，并让读者逐步核验证书。输入都是虚构的严格偏好。

## 用自己的偏好表试算

Python 3 标准库即可运行。以下命令在本项目目录执行，验证环境为 Linux、CPython 3.12.14。

```sh
python repair.py solve examples/cycle4.json > my-repair.json
python repair.py verify examples/cycle4.json my-repair.json --optimal
```

复制 `examples/cycle4.json`，把每个人的名字作为键，将其余人按从喜欢到不喜欢的顺序排成数组。支持 2、4、6、8、10 人、任意非空白字符串名称，允许标准输入 `-`。每行必须含所有其他人各一次。重复键、缺人、并列或不完整排序返回退出码 2。更多人数会快速增加完美配对与分支的数量，当前入口限于小型实验。

输出中的 `matching` 是目标配对，`blockers_before` 和 `blockers_after` 都相对于这同一个配对。每条 `swaps` 指示在 `person` 的**当前行**互换相邻的 `left`、`right`。例如四人输出的唯一一步将 B 的行从 C、A、D 变成 A、C、D。`repaired_preferences` 可直接作为新输入。若存在并列最优方案，程序返回按名称排序的确定性搜索得到的第一个。[完整证书](evidence/cycle4-repair.json)

默认模式允许任选完美配对。要保持一个指定配对，给求解和核验命令都传入同一份名单。

```sh
python repair.py solve examples/shared6.json --matching examples/target6.json > fixed-repair.json
python repair.py verify examples/shared6.json fixed-repair.json --matching examples/target6.json --optimal
```

六人示例中 A–B 和 A–C 同时阻挡指定配对。把 D 在 A 的排序中连续上移两位，就能消除两条边。各边单独计算的最低代价分别为 2 和 1，直接相加会把共享的一步算两次。证书重放会检查输入指纹、配对、每一步合法性、前后阻挡和最终排序。`--optimal` 另外重新执行精确搜索以复核最小代价。四人独立的全图最短路对照见下。[六人证书](evidence/shared6-repair.json)

## 实验结果

原始问题只问当前偏好是否可稳定配对。这个学习实验还问，所有允许的虚构档案中，最近的可稳定档案离输入有多远。距离是各行相邻交换次数之和，固定目标配对与自由选择配对各有独立的答案。

|输入和目标|实测结果|
|---|---|
|全部 1,296 个四人档案，任选配对|1,248 个原本可稳定配对。其余 48 个的最小距离均为 1。|
|上述档案 × 3 个固定配对|3,888 个最小距离中，0、1、2、3、4 步的个数依次为 1,398、1,332、858、252、48。|
|6、8、10 人的 288 份有种子档案|每一例的零代价判断都与单独枚举原始稳定配对的基线一致。两种抽样条件下的结果分列于研究记录。|

四人实验把修订器的 5,184 个结果与直接生成所有合法邻位交换的 BFS 逐项比较，分歧数为 0。每个输出都经过重放和另一种阻挡检查。四人穷举给出了有限范围内的完整交叉验证；更大规模的抽样独立验证零代价判断及修订的可行性。数学归约、失败条件和证据边界见研究记录。[研究与来源](docs/research.md) · [逐档结果](evidence/four.csv) · [288 次抽样](evidence/sizes.csv)

## 复现

```sh
python v0_probe.py
python -m unittest -v test_cli
python study.py --out my-results
diff evidence/four.csv my-results/four.csv
diff evidence/sizes.csv my-results/sizes.csv
diff evidence/summary.json my-results/summary.json
```

`repair.py` 含修订器及重放入口，`oracle4.py` 只实现独立的直接邻位图，`v0_probe.py` 验证配偶提升假设，`study.py` 生成完整比较和规模对照。`evidence/` 保留实际输出，`examples/` 保存小型输入。实现和生成数据均为本批次编写，来源仅作方法与问题参照，无第三方数据或程序依赖。项目负责人为批次 20261202-2ead8e54c8 的 P04，代理角色 /root/p04。[迭代记录](docs/stages.md)

## 为什么这个八人档案一定要改两次

```bash
python bounds.py examples/two-cycles.json
python repair.py solve examples/two-cycles.json
```

上界来自可重放的两步修订。下界检查器枚举互不重叠、成员全部优先组内且组内无稳定解的偶数组。若完全未动某组，组内全配就有阻挡对；若有人外配，外配人数为正偶数，其中两位都更愿意彼此配对。每个这样的组至少需要一次组员偏好改动。检查器求能同时使用的最大不相交组数，在此返回 2。一般输入该界可能为零；它是能独立解释的下界。[下界](evidence/two-cycles-bound.json) · [上界证书](evidence/two-cycles-repair.json)

## 发布与独立复验

[独立审查与修正记录](reviews/README.md) · [可直接查看的成果](evidence/two-cycles-bound.json) · [三项参照及选题依据](../_lab/batches/20261202-2ead8e54c8/briefs/P04.json)

本项目的最终源码、数据和实测记录与提交 `c132e2481504` 对应。各阶段清单保留当时版本的指纹，发布后的归档文件可用[整包校验](../_lab/batches/20261202-2ead8e54c8/verification/)核对。
