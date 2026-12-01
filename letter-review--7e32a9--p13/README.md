# 信件复核 · Letter Review

在本地训练一份短信分类器，查看重复短信如何影响留出评估，以及概率校准对误判和置信度的影响。单条解释把词项贡献还原成可逐项核对的对数几率。

## 使用

Python 3.10+，核心命令只用标准库。合成样例无需网络。

```sh
python -B letter_review.py --tsv examples/synthetic.tsv
python -B letter_review.py --uci
python -B letter_review.py --uci --mistakes
printf '%s\n' 'Claim bonus prize near the office' | python -B letter_review.py --tsv examples/synthetic.tsv --explain
```

`--uci` 通过 HTTPS 下载约 200 KB 的 UCI ZIP，在内存校验 SHA-256 并解析。不联网时可用 `--uci-zip PATH` 指向相同的 ZIP。也可以用 `--tsv PATH` 读自有 UTF-8 语料（支持文件开头的 BOM），每行由 `ham` 或 `spam`、一个制表符及消息组成。每类至少需要五组独立、标签一致的短信。输入错误时返回 2。

默认 JSON 输出混淆矩阵、Brier 分数、对数损失、分箱校准误差及各箱计数。对数损失使用有符号对数几率的数值稳定 softplus，保留极端误判的实际损失。用 `--mistakes` 查看两个模型凡有一方预测错误的留出项局部序号、人工标签与两种概率。序号仅对应当前数据、种子和拆分。用 `--explain` 从标准输入读一条自有短信，返回模型先验、每个已知词项的次数和加权贡献。解释输出包含来自该条输入的词，请按本地工作文件处理。

## 机制和证据

每句经 NFKC、Unicode 大小写折叠、数字替换和词项切分。相同词序组成一组，每组最多保留一条。标签矛盾的组舍弃。按标签及稳定的种子散列分配到训练、校准和测试，约为 60% / 20% / 20%。训练采用加一平滑的多项式朴素贝叶斯。概率校准只使用校准集，采用带 L2 惩罚的逻辑拟合。其输入分数限制在 ±60。原始对数几率由先验加上词项频率乘对数似然比组成，未见词被忽略并单独计数。

实际 UCI 数据包含 5,574 行，去重后 5,096 组，训练 / 校准 / 测试为 3,058 / 1,019 / 1,019，测试含 119 条 spam。固定阈值是 0.5。

| 方法 | 真阳性 | 假阳性 | 假阴性 | Brier | 对数损失 | ECE（10 箱） |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 训练集 spam 比率 | 0 | 0 | 119 | 0.10314 | 0.36046 | 0.00004 |
| 原始朴素贝叶斯 | 111 | 3 | 8 | 0.01132 | 0.10723 | 0.01220 |
| 独立校准 | 106 | 1 | 13 | 0.01205 | 0.06459 | 0.01424 |

校准在此拆分降低对数损失，Brier 和 ECE 略升。校准后少过滤了 2 条正常短信，也多放过了 5 条垃圾短信。常数基线的单箱 ECE 可因分层比例接近而很小，它仍然没有识别任何垃圾短信。留出仅按规范化的词序分组，无法排除语义近似模板，也没有时间或真实用户维度。历史英文数据上的分数不能推断实际收件箱表现。

[实际 UCI 汇总](evidence/uci.json) · [合成解释](evidence/explanation.json) · [误判输出例](evidence/synthetic-mistakes.json)

## 来源与参照

- UCI Machine Learning Repository 的 SMS Spam Collection 数据页列出语料构成、来源和 CC BY 4.0。ZIP 附带 Almeida 和 Gómez Hidalgo 的早期版权及免责声明。项目仅保存汇总和原创合成样本，原文、词表和单条真实数据预测只在内存中处理。 [UCI 数据页](https://archive.ics.uci.edu/dataset/228/sms+spam+collection)
- 实读 scikit-learn 文档的多项式词频与平滑公式。独立用 scikit-learn 1.8.0 和相同划分复核 1,019 个原始测试分数，最大绝对对数几率差为 1.17e−12。 [朴素贝叶斯文档](https://scikit-learn.org/stable/modules/naive_bayes.html)
- 实读 NLTK 第六章的训练、分类误差和信息特征实例。这里报告每个输入的可加贡献，并让误判列表与所选阈值和固定拆分对应。 [分类与误差分析](https://www.nltk.org/book/ch06.html)

## 复验与迭代

```sh
python -B -m unittest -v
python -B letter_review.py --uci > reproduced.json
cmp reproduced.json evidence/uci.json
python -B verify_sklearn.py
```

最后一个交叉核对命令可选，需 scikit-learn 1.8.0。真实评估记录来自 Python 3.12.14。V0 检查分组隔离、手工可重建的词项贡献、隐私边界。V1 加入独立校准、错误序号和真实数据工作流。针对长消息补了校准输入变换一致性回归测试。V2 修复极端预测损失和 BOM 解析。V3 用 8 个新种子重复划分及训练。独立初审及修订证据见 [REVIEW.md](REVIEW.md)，V2、V3 等待独立复验。

V3 八个拆分中，对数损失均下降，差值范围为 −0.05921 至 −0.01256，中位数 −0.04714。Brier 在 7 个拆分下降，十箱 ECE 在 6 个拆分下降。保留固定主拆分上两者均上升的结果。每个种子对同一语料做分组留出，拆分之间共享语料，故这些次数只描述拆分敏感性。 [方案](V3.md) · [逐拆分数据](evidence/sensitivity.json)

```sh
python -B sensitivity.py > produced.json
cmp produced.json evidence/sensitivity.json
```
