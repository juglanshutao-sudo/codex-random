# 词性复核台 · Margin Tagger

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
