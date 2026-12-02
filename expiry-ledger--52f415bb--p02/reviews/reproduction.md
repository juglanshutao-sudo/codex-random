# P02 独立复现与反例审查

评审代理 `/root/review_repro`。审查提交 `93add1d948142ff145b84c23f53d7581096bd25b`。依 Git 树逐文件核对当前项目（后置绑定提交号的顶层 project.json 除外）；本轮受测源码、输入、冻结结果均与提交一致。运行环境为 Python 3.12.14，Linux x86-64，NumPy 2.3.5、SciPy 1.17.0。

## 全量结果

项目目录运行 `MPLCONFIGDIR=/tmp/review_repro/mpl OPENBLAS_NUM_THREADS=1 python -B experiment.py batch --out /tmp/review_repro/p02`。正式 8 条件与期末清算敏感性 8 条件分别有 7 和 4 条件弥合至少一半差额。每个主条件 4096 条随机路径，最大绝对标准化差为 3.31907。逐项比对 conditions、components、simulation、spike-traces、target-grid 五张 CSV 和 PNG，均与审查提交逐字节相同。6 项原有测试通过。

## 独立精确对照

`python -B reviews/reproduction_oracle.py` 按单件到期天数构造 FIFO 状态，逐路径按有理数累计成本，从最后一天向前最小化。没有调用项目的概率传播、计价或状态转移。测试寿命 1/2/3、提前期 1 日、上限 2、5 天、需求持续概率 0、2/3、1，交叉期末清算开关；两种状态采用不同的分数需求概率。枚举各年龄向量、累计天数和需求状态，共 2,340 个动作。全部命中精确最优动作，各条件初始最优值与双精度实现最大绝对差 3.56e-15。[独立原始数值](reproduction_raw.txt)

最不利的主条件为寿命 3、持续概率 0.5、报损成本 5；弥合率 0.411799，低于阈值。增设期末清算时，寿命 4、持续概率 0.5、报损成本 5 的弥合率降为 0.094002。该规则的登记假设在指定八个条件内获得支持，只能外推到文中定义的成本、需求及库存模型。未检出影响复现的缺陷；通过。

## 换算币值和策略迁移复验

被审提交 `5b44a857599d8a78ab72e3e7a239d98417bef6cf`，工作区源码与提交相符。执行 `OPENBLAS_NUM_THREADS=1 python -B transfer.py /tmp/review_repro/transfer-v3.csv`，27 行输出与发布 evidence/v3-transfer.csv 字节完全相同。用 `python -B reviews/reproduction_v3_oracle.py /tmp/review_repro/transfer-v3.csv` 作两项独立检查。第一，在九日、两天寿命、上限两件、期末清算的条件下按 1e-13、1e-7、1、1e4、1e11 同比换算四类成本。各单位下基线目标都是 [3,6]、修正目标都是 [2,6]，归一化成本分别为 91.158246、90.403953，最优成本 88.202692。第二，以实际逐件剩余寿命的排序元组和稀疏状态概率字典独立传播冻结动作；对 27 次回放分别校验成本、失销量、过期量，全部 81 个比较的最大绝对差 1.97e-12。7 项随附测试通过。修正及迁移实验在声明模型内通过。[复验原始数值](reproduction_v3_raw.txt)
