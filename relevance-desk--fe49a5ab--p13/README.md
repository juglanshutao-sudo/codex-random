# Relevance Desk · 为一个问题训练本地检索排序

读到一条相关记录时，给它做标记。下一页会显示哪些尚未判读的文档上升、它们与训练后的查询共享哪些词，以及这些词来自哪一段原文。一个 SQLite 文件保存原始资料、拟合词表、查询和每一次改判，复制到另一目录仍能重开。

## 跑一次河岸资料筛选

使用 Python 3.10+ 标准库，在本目录下运行。用尚不存在的文件名创建会话。示例的八份小型记录由项目原创，混合河岸和金融两种 bank 的含义。

```sh
python3 -B desk.py new creek.sqlite examples/records.csv bank
python3 -B desk.py rank creek.sqlite
python3 -B desk.py show creek.sqlite r1
python3 -B desk.py judge creek.sqlite r1 relevant --note 'river morphology'
python3 -B desk.py judge creek.sqlite r2 nonrelevant --note 'financial sense'
python3 -B desk.py rank creek.sqlite --limit 4
python3 -B desk.py compare creek.sqlite 0 2 r3
python3 -B desk.py history creek.sqlite
python3 -B desk.py rank creek.sqlite --at 0 --all --json
```

两次判读后，Willow cuttings 从剩余六篇中的第 3 升到第 2，贡献最大的词为 willow，随后有 creek 和 sediment。initial 一栏是**同一组候选**在原始查询下的名次。score 为余弦相似度，gain 为名次提升，JSON 包含未截断的全部词项贡献。judge 的 clear 操作把记录送回待筛集合，直接改判也会保留旧决定。用 --at N 回到指定的历史修订。[初检](evidence/initial.txt) · [反馈后](evidence/session.txt) · [决策记录](evidence/history.json)

自有资料使用 UTF-8 CSV，表头为 id,title,text,source。id 唯一，source 可填页码、档案号或网址，text 允许为空字符串。show 可随时阅读完整资料。rank 默认只列待筛项目，--all 加入已判记录。相等得分先按内容哈希排序，同内容再按 ID。零得分表示没有重合的有效词；领域词汇完全缺失时可从一份已知样例开始反馈。

## 两次决定之间，为什么一篇文章上升了？

`compare 文件 起点修订 终点修订 文档ID` 在两个时点都使用同一个完整文集。它给出当时的判读状态、全库名次、余弦分数、分数变化最大的词、相关原文和区间内的决定。指定反向修订可检查撤回改判的影响。加 --json 导出所有变动词；带符号的词项差值相加等于总分差。上面的河岸样例在全库从第 5 到第 4。默认 rank 排除当时已判过的文档，因此其名次还取决于尚待判读的集合。[实际对比](evidence/creek-comparison.txt)

在真实标题中复查一次。下面的命令从第 0 折的 **1,352 个训练标题**建档，取原查询排名的前 20 项，依次重放其已发表的纳入或排除决定。脚本选择在第 5 至 20 次决定间名次上升最多的未判读标题，无需读取它的标签。*Statistical Reliability with Applications* 从第 1,301 到第 585。新贡献 statistical 带来的分数为 0.03447，文章原先位于大量零分并列记录中。这个例子帮助检查排序变化的来源；衡量筛选质量的未见数据另见下一节。用 history 或 compare 可以继续操作留下的 SQLite 会话。[完整回放](evidence/revision-comparison.txt)

```sh
python3 -B benchmark/replay_review.py kitchenham.sqlite
python3 -B desk.py compare kitchenham.sqlite 5 20 c79d92c7534b8aa438a44171843108bc0d2ca6e57b052a1a2c57cc40b8f4321f --json
```

摘录按 Unicode NFKC 规范化后展示，能在长文本末尾找到组合重音等规范等价的词。show 返回存入会话时保留的拼写。JSON 的 excerpt_form 标记摘录的规范化形式。

## 独立于反馈的人工决定

使用 Kitchenham 2010 软件工程三级研究的 1,698 个去重标题，其中 45 项最终纳入。五折轮流留出。模型只在训练折拟合 IDF，读入初检前 20 项的纳入决定，保留其他所有标签。每次在同一未见折比较原查询与反馈查询。AP 是每遇到一篇相关记录时的排名精度均值，Recall@20 是未见相关记录在前二十中的比例。五折等权平均 AP 从 **0.1409 到 0.1861**，Recall@20 从 **0.2355 到 0.2870**。三折的 Recall@20 原地不动。这次结果仅覆盖一个审查问题和标题文本。[分折结果](evidence/metrics.csv) · [全量逐项排名](evidence/heldout.csv) · [数据权利与上游复核](benchmark/SOURCES.md)

```sh
python3 -B benchmark/evaluate.py --pairs /tmp/desk-ranks.csv > /tmp/desk-metrics.csv
cmp evidence/metrics.csv /tmp/desk-metrics.csv
cmp evidence/heldout.csv /tmp/desk-ranks.csv
python3 -B -m unittest -v
```

## 实现与参照

标题和正文经 Unicode NFKC、casefold 和分词，用 1+log(tf) 与平滑 IDF 加权后 L2 归一化。Rocchio 从原查询出发，加 0.75 倍相关类中心，减 0.15 倍不相关类中心，剪去负权并重新归一化。每项解释是查询词权与文档词权之积，和等于总分。一个会话服务一个查询。词项模型依赖词形重合，对跨语种同义词和中文连续文本的分词能力有限。软件不自动决定审查的停止条件。

2026-12-01 查看以下实际工作流、公式示例与数据发布说明。没有运行参照产品，结果比较针对本项目的无反馈基线。

- ASReview LAB 的 Screening 和 Simulate a review 文档描述查看标题及摘要、人工二选一、重排剩余项、改判保存与使用完整标注回放。项目据此实现自有资料离线筛选和时间点回放；多人协作和主动学习停止研究属于 ASReview 的更广范围。[筛选](https://asreview.readthedocs.io/en/stable/lab/screening.html) · [回放](https://asreview.readthedocs.io/en/stable/lab/simulation_overview.html)
- scikit-learn 的 Feature extraction §8.2.3 解释平滑 IDF、单位范数及其逐步数值例子。项目沿用这个可手算的归一化形式，学习词维度能逐项解释；实现使用标准库稀疏映射，适合个人小语料。[特征提取与算例](https://scikit-learn.org/stable/modules/feature_extraction.html#tfidf-term-weighting)
- FASTREAD v1.3 的发布记录区分事后重建的数据与原作者提供的 Kitchenham 记录，并说明已有纠错；这里使用后者、检查显式重复项、保留全部未见结果。FASTREAD 的完整主动学习策略超出本作品范围。[数据及勘误说明](https://zenodo.org/records/1162952)

P13 · 20261201-fe49a5ab · 作者 /root/p13 · Linux，CPython 3.12.14。工具为 Python、SQLite、来源检索及实际命令行回放。项目源码与河岸样例为本项目编写；外部评测标题的授权归属见数据说明。[立项与预定评测](docs/design.md) · [迭代](docs/iterations.md)
