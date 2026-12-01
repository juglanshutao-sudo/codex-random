# 语料来源与可再分发条件

Alexander Hamilton、James Madison、John Jay 于 1787—1788 年以 Publius 名义发表的 85 篇英文文章，原文在美国属于公有领域。采用 GITenberg 保存的英文 ASCII 版（编号 1404，2009 年 11 月 6 日版）。字节 SHA-256 为 `64dd04d805964a7c8f946072fcc8ba11d01613c8e6faf908511a28930dcb28e1`，Git 提交为 `7effe9c7518aa38e80f23664419a3e28b7993127`。发布的 JSONL 只含公版文章正文选段与自建编号，去掉卷首、商标、附加许可页、署名区及篇尾注释；按源版条款 1.C 使用公版正文。其他法域适用当地版权法。[固定字节原件与原版条款](https://raw.githubusercontent.com/GITenberg/The-Federalist-Papers_1404/7effe9c7518aa38e80f23664419a3e28b7993127/1404.txt) · [完整篇目与作者的国会图书馆目录](https://guides.loc.gov/federalist-papers/full-text)

每篇从致纽约人民的称谓后开始，以单独 PUBLIUS 署名行或篇末为界。按空行分自然段，仅保留至少 30 个空白分隔词的段，每篇最多取最前 10 个合格段。展开硬换行成一个空格，保留版面原有拼写及大小写。ID 如 F47-p10 中的 p10 指**筛选前**正文自然段的序号；`line` 是固定原件第一行从 1 计的段落起始行。审核者可用篇号定位目录，再回原版行号查核引文。

第 83 篇预先分为全新来稿，用于重开模型推断；其余篇号为 5 的倍数者作为留出篇。训练 67 篇 628 段，留出 17 篇 166 段，全新 1 篇 10 段。篇号和来源行号不参与词向量拟合。选取靠前段会低估篇末论点，古英语拼写与主题相关的生僻词也容易落在 1,600 词之外。

```bash
curl -fL 'https://raw.githubusercontent.com/GITenberg/The-Federalist-Papers_1404/7effe9c7518aa38e80f23664419a3e28b7993127/1404.txt' -o /tmp/lantern-1404.txt
python tools/extract_corpus.py /tmp/lantern-1404.txt /tmp/lantern-fixtures
cmp fixtures/federalist.jsonl /tmp/lantern-fixtures/federalist.jsonl
cmp fixtures/unseen.jsonl /tmp/lantern-fixtures/unseen.jsonl
```

模型文件为 gzip 压缩的 JSON，包含训练词表、IDF、主题矩阵、停用词和 SHA-256 完整性校验。停用词来自 scikit-learn 1.8.0 的 ENGLISH_STOP_WORDS，源文件将其追溯到 Glasgow Information Retrieval Group。[第三方许可](scikit-learn-COPYING.txt) · [固定版本源码](https://github.com/scikit-learn/scikit-learn/blob/1.8.0/sklearn/feature_extraction/_stop_words.py)
