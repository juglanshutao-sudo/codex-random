# 断词工坊 · Hyphen Lab

给维护美式英文排印词表的编辑。输入一个词，可以查看每个字母间隙的模型分数、核对 TUGboat 已出版的例外，再按本社规范录入勘误。排七个等宽栏位时，`Hyphenation` 会留下 `Hyphen-`，余下的 `ation` 移至下一行。技术稿的生词、专名和出版社特例都可在本地试排。[实录](evidence/workflow.txt)

## 从试排到保存

进入项目目录，运行以下命令。只需 Python 3.9 或以上及标准库，已在 Python 3.12.14 验证。仓库随附模型和两份来源表，可以离线使用。

```sh
python hyphen_lab.py predict hyphenation proofreader --explain
python hyphen_lab.py fit Hyphenation 7
python hyphen_lab.py lookup acrylaldehyde
python hyphen_lab.py train --labels examples/house.txt --output house.json
python hyphen_lab.py correct proof-reader --model house.json --output house.json
python hyphen_lab.py predict Proofreader --model house.json
```

- `predict` 给出候选。开启 `--explain` 后，每行列出字母间隙、最终开合、线性模型总分和绝对贡献最大的三项。正分打开断点，分数没有经过概率校准。遇到本社勘误时，以编辑指定的位置为准，旁列模型分仍可比较。
- `fit` 的数值表示本行剩余等宽字符数，包括行末新添的连字符。默认至少保留左二、右三字母，从模型和 Plain TeX 模式均支持的位置选最右可用点。无处可断会整词移行。可用 `--left-min 2 --right-min 2` 修改排印规范，用 `--engine model` 查看学习器单独试排的结果。已确认的本社勘误优先，两端字数限制仍生效。
- `lookup` 显示出版标注及原文件行号，便于查验。词表只收例外，未收录的词仍可预测。
- `train` 总是从发布词表的训练分区重新学习。可附加自己的 UTF-8 词表，每行一个单词，用 `-` 标断点，整词无连字符表示禁止断开。空行和以 `#` 开头的行会略过。本社例词作为监督样本参与重新训练，并在模型内保留精确覆盖。输入限 1–128 个 ASCII 字母，预测保留输入大小写。
- `correct` 从模型继承已有勘误，加入一个或多个新标注，再训练并原子保存到指定文件。同批冲突标注会报错，另一次明确修订可覆盖上一版。仓库中 `examples/house.txt` 是原创教学示例。

## 这套模型学到了什么

从字符间的每一个间隙产生一个二元样本，观察边界距离、左右 1–4 字母、8 种跨界组合及元辅音形态。固定种子 15061 打乱样本并训练 9 轮，错误边界触发感知机更新，以训练各步权重的时间平均值预测。发布模型含 21,549 个非零权重。相邻二字母多数投票基线只看同一训练区中有多少次这一字母组合应断开，平票时保持相连。[训练与评估实现](hyphen_model.py)

版本固定的 TUGboat 例外表提供 1,753 个不同词形，其中 47 个没有断点。对小写词首五字母分组，用固定 SHA-256 分桶得到 1,234 个训练词、160 个开发词、359 个测试词。独立复核没有发现训练区与测试区共用前五字母或直接复数 `+s` 词对。此分组只能降低近邻词形泄漏，无法隔离所有词根。勘误涉及测试词的前五字母组时，程序拒绝将该模型用于独立评估。[分区审计](evidence/audit.json)

下表来自 359 个留出词的全部 3,060 个内部间隙，以出版例外为参照，不施加试排栏宽或首尾长度限制。“全词命中”要求每个间隙都正确。

|方法|命中 / 错加 / 漏掉断点|精确率|召回率|F1|全词命中|
|---|---:|---:|---:|---:|---:|
|学习器|371 / 192 / 296|65.90%|55.62%|0.60325|97 / 359|
|相邻二字母多数投票|89 / 100 / 578|47.09%|13.34%|0.20794|12 / 359|
|Plain TeX 模式阅读器|229 / 238 / 438|49.04%|34.33%|0.40388|2 / 359|
|两法同意才推荐|147 / 52 / 520|73.87%|22.04%|0.33949|15 / 359|

例外表刻意收录常规模式容易出错的单词，模式基线的数值只反映这组难词。选择两法同意会提高候选精确率，同时明显减少可用断点，适用于编辑优先检查少量建议的工作流。普通英文正文及其他语言的准确率仍待测量。[逐词错误与计数](evidence/holdout.json)

例如出版标注 `acryl-alde-hyde`，学习器给出 `acryl-al-dehyde`，在第 7 个字母后错加，在第 9 个字母后漏掉。对于 `acryl-amides`，结果 `acryl-am-ides` 多给了一处。每个错误条目保存原词、两种拼写和字符偏移，可直接用 `lookup` 核实。

## 参照、取舍和许可

- TUGboat 编辑定期汇集美式英语断词例外，表头给出纠错联系渠道。项目从 TeX Live 随附的 2021 版 `ushyphex.tex` 直接读取 `\hyphenation{…}` 内的全部空白分隔词项，包括同一行的三个罗马字转写词。数据保留 TeX Users Group 原许可。实查包说明、文件许可与本地源文件。[CTAN hyphenex](https://ctan.org/pkg/hyphenex) · [数据原件](data/ushyphex.tex)
- Liang 对 TeX82 的研究从已有断词词典学习支持切分和抑制切分的字符模式。项目采用可重训的线性分类器，提供单个间隙的特征证据，另行读取完整 Plain TeX 模式作比较。参考了论文摘要，实际读取模式和例外表并与本机 TeX 对照。[Liang 论文](https://www.tug.org/docs/liang/liang-thesis.pdf) · [未改动的 Plain TeX 模式及许可](data/hyphen.tex)
- Pyphen 文档演示输入单词、列出断点及给定宽度后返回两段。工坊借鉴这一实际输入输出，额外显示模型与模式的分歧，以及可在本地修订的监督样本。仅查看官方示例，未对 Pyphen 运行测速。[Pyphen 官方用法](https://pyphen.org/)

在 TeX 3.141592653 中设置两侧最短为 1，用 `\showhyphens` 检查全部 1,753 词。与等宽 cmtt10 输出逐词一致。切换到 cmr10 字体后，`raffish`、`raffishly` 的引擎输出各少一处，这一差异能单独通过更换字体复现。这里的试排只度量等宽栏位；具体字号、连字与段落断行须在实际排版引擎确认。[字体验证](evidence/audit.json)

原创 Python 代码、示例和工具采用 MIT 许可。两份第三方源文件保留各自原版版权头和条款，训练权重与评估均来自随附的 TUG 数据。[代码许可](LICENSE) · [输入与产物摘要](data/PROVENANCE.md)

## 复现与审查

```sh
python -B hyphen_lab.py train --output rebuilt.json
python -B hyphen_lab.py evaluate > my-holdout.json
python -B tools/demo.py
python -B tools/audit.py
python -B -m unittest discover -s tests -v
```

如本机装有 Plain TeX，可另外运行 `python -B tools/audit.py --native-tex` 比较实际引擎。日常预测、试排和训练全部在本地完成。[阶段记录](evidence/stages.md) · [独立评审](review/P15-p16.md) · [测试实录](evidence/tests.txt)
