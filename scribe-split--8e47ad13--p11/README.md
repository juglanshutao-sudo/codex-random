# Scribe Split · 文稿交接复核台

数字人文编辑拿到一篇多人合写、署名不全的文稿时，可以用有可靠署名的参照片段训练各自的字符模型，找出值得逐段核对的位置。命令行展示每位候选人的交叉熵，保留初判、编辑改判理由与修订历史，导出可以交给同事的 TSV。原文与模型均留在本地。负责人 /root/p11，批次 20261201-8e47ad13。

## 从文稿到校订表

Python 3.10+，仅用标准库，在本目录运行。完整验收也可从任意目录执行本目录的 verify.sh。

```sh
python3 scribe.py train data/train.json /tmp/scribe-model.json
python3 scribe.py analyze /tmp/scribe-model.json data/manuscript.txt /tmp/scribe-case.json
python3 scribe.py show /tmp/scribe-case.json
python3 scribe.py revise /tmp/scribe-case.json 3 Madison --reason '核对第38篇署名原文' --out /tmp/review.json
python3 scribe.py export /tmp/review.json > /tmp/review.tsv
python3 evaluate.py data/train.json data/held.json
./verify.sh
```

训练文件是 JSON 数组，每篇独立文稿需要唯一的 id、author 和非空 paragraphs 字符串数组。输入文稿用空行分段，保留段内换行。每段从 1 编号。修订接受候选名或问号 `?`（待核），两侧未定边界在 TSV 中留空。保存 JSON 可随时重开并再次修订。演示的四段依次来自 Hamilton 第 7 篇、Madison 第 38 篇，各两段，均来自按完整文稿隔离的评估集。[已导出的校订表](evidence/review.tsv)

## 分数如何解读

每位作者单独计数。字符为 Unicode NFC 后 casefold 的码点，所有作者共享字符表和未见字符桶。默认三元模型以加 0.5 的一元概率打底，长上下文按 8 个低阶伪观测插值。段首重置上下文。bpc 是每字符负对数概率（底 2），数值越小，参照文本对这一段的预测越好。解码器最大化各段完整自然对数似然之和，每次换人扣 `--cost`（默认 6 nats）。长段贡献更大。即使某段两位作者分差很小，前后文仍可决定其归属。没有概率校准，未列入的作者也会被迫归给已知作者，需人工标记待核。

## 实测范围

预先选定 8 篇训练、4 篇留出。每篇训练文稿至多取开头 8 个至少 180 字符的正文段，每篇留出文稿取 4 段；文号、标题、报讯、署名及致读者的套语不进入模型。每对留出文稿分别构造连续拼接、交替拼接和单作者布局，比较完全相同的输入、候选与训练数据。变换布局重用了同一批 16 段，不能把它们当成新增独立观测。

|布局|独立逐段正确|切换代价 6 正确|固定 Hamilton 正确|序列模型边界 TP / FP / FN|
|---|---:|---:|---:|---|
|连续拼接|13/16|13/16|8/16|0 / 3 / 2|
|逐段交替|13/16|12/16|8/16|9 / 0 / 5|
|单作者|13/16|13/16|8/16|0 / 3 / 0|

两篇连续拼接文稿的真实交接点都漏报，虽然 16 段中有 13 段署名判对。逐段准确率不能代表边界可用性。这里没有盲调测试代价，也未剔除错判。题材、转引、时期与作者用词相互混杂。本样本不足以支持对匿名文稿作身份认定。[逐段真值、预测与原始计数](evidence/evaluation.json)

## 工作流证据与参照

2026-12-01 查阅以下文档。PAN 的公开任务说明将合著文稿的相邻段作者切换设为评价对象，且专设主题相似程度不同的难度。stylo 的 rolling.classify 工作流实际用于探索合著文本随位置出现的作者迹象。这直接支持“编辑需要定位疑似交接”的使用情境；将逐段修订理由保存供复核，是本项目的设计判断。没有开展用户访谈。

|参照|具体观察和本项目取舍|
|---|---|
|[PAN 2024 Multi-Author Writing Style Analysis](https://pan.webis.de/clef24/pan24-web/style-change-detection.html)|查阅任务、数据和边界评价。这里可回看每个边界的 TP/FP/FN，但依赖有标签的候选样本，没有参加 PAN 或使用其数据。|
|[stylo in a nutshell](https://computationalstylistics.github.io/stylo_nutshell/)|查阅 rolling.classify 的滑窗归属和强度图说明。本工具将输出对齐真实段落并保存改判。窗口曲线、更广泛的特征与可视分析属于 stylo 的优势。|
|[NLTK Language Modeling](https://www.nltk.org/api/nltk.lm.html)|查阅 score、logscore、Lidstone 和插值模型说明。以共享字符表、平滑和显式 OOV 计算可比较分数。这里仅实现一种模型族，未运行 NLTK 对照。|

## 数据和再现

历史正文为美国公版 1787–1788 年《联邦党人文集》选段。数据取自 GITenberg 保存的 Gutenberg #1404 ASCII 版，由 The Constitution Society 与匿名志愿者制作电子文本。仅随附公版原作正文及本项目来源索引，篇目署名沿用该版本。用户在美国之外应按所在地法律确认公版状态。按完整文件 SHA-256 校验后，`python3 data/extract.py /path/to/1404.txt /existing/output` 可重新抽取两个 JSON。示例拼接与微型探针由本项目构造，历史作家没有合写这些示例文稿。原始语料、构造顺序、实际训练与推断明确分开。工具 Python 标准库、curl、shell。源码及原创测试、文档采用 MIT（见 LICENSE）。[原始电子文本](https://raw.githubusercontent.com/GITenberg/The-Federalist-Papers_1404/master/1404.txt) · [版本目录](https://www.gutenberg.org/ebooks/1404)

## 把复核时间用在哪一段

`python3 scribe.py show /tmp/scribe-case.json --priority` 按改判整条路径需要牺牲的分数从小到大排序。程序正、反各解码一次，求每个位置强制为另一作者时其余所有段可自由重排的最佳总分。与原最佳总分之差为路径代价差（nats），零表示存在并列解。样稿第 4 段代价差 9.546，排在第 2 段（19.745）前，第一段（56.759）排最后。这个次序反映当前候选与模型的敏感程度，不能换算为真实署名的概率。[样稿的复核次序](evidence/queue.txt)

例如编辑可用 `revise /tmp/scribe-case.json 4 '?' --reason '等候核对第38篇' --out /tmp/pending.json`（在前面加 `python3 scribe.py`），随后在 pending.json 上再次运行 revise 将第 4 段恢复为 Madison。独立的 model_author 和两次 revisions 均保留。保存自早期版本的案件可继续显示、改判和导出；重新分析原稿可得到路径代价差。

配对评估入口仅接受两个完全匹配的候选集合、每人相同数目的独立文稿，按作者内文号字符串排序后两两配对，每对段数须相同。训练/普通稿件分析支持任意两个或更多候选。问号专用于人工标记待核。
