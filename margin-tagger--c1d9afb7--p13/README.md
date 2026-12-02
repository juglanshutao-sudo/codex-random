# 边栏标注 · Margin Tagger

把每行一句的分词文本变成可编辑的词性标注表。先看模型最难区分的两个词性，再标记接受或改判。导出保留模型原判的 CoNLL-U，可直接加入下一轮训练。适合语料标注人员在离线环境内试做英文 UPOS。Python 3.10+，仅使用标准库。

## 先试一次复核

进入本目录，直接使用附带的航空问询模型。

```sh
python3 tagger.py queue evidence/model.json.gz examples/inquiry.txt --limit 5
python3 tagger.py tag evidence/model.json.gz examples/inquiry.txt -o sheet.tsv
```

打开 `sheet.tsv`，只改 `reviewed` 一列。逐词填入确认的 UPOS，包括接受原判的词。样例第三句 *can i book online* 中，模型把 *online* 判为 NUM，示范复核将其改为 ADV。输入每行一句，标点也要先按目标语料的分词方式用空格分开。模型不自动拆分原始自然语言文本。

```sh
python3 tagger.py review evidence/model.json.gz examples/inquiry.txt sheet.tsv -o corrected.conllu
```

若只改了部分词，并已决定整批接受其余建议，在上面命令末尾加 `--accept-rest`。导出会区分手工接受、手工修正和整批接受。校验会核对模型、输入词序列、行号和全部原始建议，误删或改错行时终止。可直接查看[原始表](evidence/predictions.tsv)、[作者填写的表](evidence/decisions.tsv)和[导出](evidence/reviewed.conllu)。

## 只复核最难的两个词

生成一张两行的复核表，每行都有句内上下文。按文件中的 `sentence` 和 `token` 定位原文，在 `reviewed` 列逐行填入你的决定，然后保存。跳过的词不需要复制进工作表。

```sh
python3 tagger.py queue evidence/model.json.gz examples/inquiry.txt --limit 2 --worksheet -o priority.tsv
# 编辑 priority.tsv 的 reviewed 列并保存
python3 tagger.py review evidence/model.json.gz examples/inquiry.txt priority.tsv -o partial.conllu
```

示例选出的 *online* 原判 NUM，改为 ADV。另一个词 *to* 保留 ADP。输出保留全部 17 个词的原顺序，其余 15 个词的 UPOS 为 `_`、状态为 `Pending`。需要将结果加入训练时，可用同一份复核表再次运行 `review`，加 `--accept-rest` 明确接受未选中的模型建议。每个列入优先表的词仍须填写决定。工作表可留档并再次编辑、导出。[作者填写的优先表](evidence/priority-decisions.tsv) · [部分复核结果](evidence/priority-partial.conllu)

用同一个固定模型检验选择策略：

```sh
python3 tagger.py evaluate evidence/model.json.gz data/en_atis-ud-test.conllu.gz --review-budget 100
```

在 6,580 个测试词元中，最低分差的 100 个含 38 个错误，余下 6,480 个中还有 32 个错误。队列命中率 38%，覆盖 70 个原始错误的 54.3%。评估使用已分词、带金标的航空问询，同分按原文顺序，每个进入队列的错误都按能被复核者纠正来计数。实际人工纠错率与耗时仍需使用者实测。[预算评估](evidence/v3-budget100.json)

## 换自己的语料

```sh
python3 tagger.py train data/en_atis-ud-train.conllu.gz corrected.conllu -o local.json.gz
python3 tagger.py evaluate local.json.gz data/en_atis-ud-test.conllu.gz -o scores.json
```

训练接受一个或多个十列 CoNLL-U 文件，支持 gzip。重复训练输入会重复计权。标签仅从训练集观察到的 UPOS 中预测，人工修订可选完整的 17 个 UPOS。模型文件包含词典、参数、训练句哈希、标签、种子和训练序列指纹。模型会携带训练词汇，按原始语料的访问范围保存。

`queue` 按第一、第二候选的分差升序列出词元，并显示完整句子。工作表的 `feature_deltas` 给出绝对值最大的四个“第一候选权重减第二候选权重”。负贡献支持次选，四项只是总分差的一部分。OOV 表示训练时未见该规范化词形。模型始终累加离散特征权重，包括词形、前后缀、大小写/数字形状、左右邻词和前两个预测标签。每步仅预测错误时更新两个标签的参数，最终取所有词元步更新后参数的平均。

## 从源码复现

```sh
python3 -m unittest discover -s tests -v
python3 pilot.py
python3 reproduce.py demo-run
```

最后一条指令需指定空目录，先核对随包原始文件哈希，再训练、评估、按样例复核、重新训练。全程离线，无需下载模型。预置复核决定由项目作者填写，整批导出时可逐词审计。

| 官方测试集，去除与训练完全相同的句子 | 模型正确 / 总数 | 词频基线正确 / 总数 |
| --- | ---: | ---: |
| 全部词元 | 6510 / 6580 | 6315 / 6580 |
| 已见词形 | 6473 / 6537 | 6303 / 6537 |
| 未见词形 | 37 / 43 | 12 / 43 |

训练和测试都是航空问询。只有 43 个测试未见词元，专名替换产生的近重复模板可能横跨划分。请用自己的独立文本衡量实际表现。[方法与阶段证据](docs/iterations.md) · [数据归属、许可与研究参照](docs/sources.md) · [测试集结果](evidence/v1-test.json)

[独立审查、版本与复验结果](REVIEW.md)
