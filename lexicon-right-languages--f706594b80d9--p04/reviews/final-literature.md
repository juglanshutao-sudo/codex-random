# P04 文献与研究结论终验

批次 20261202-f706594b80d9。评审 /root/literature_review，独立终验研究问题、文献及结论边界。初审基线 `b065595fc3b5bc21707e6c9d6e767fda7ff8cb31`，本次基线 `83fd7230ddd92b5ac7470ef77487344db61853bf`。从冻结对象中提取本项目，每个对象校验 SHA-1，逐字节对照工作区后在临时目录运行。环境为 Linux x86_64、Python 3.12.14。

## 初审边界与语料核验

执行 `python -B single_family.py`，输出与 evidence/single-family.csv 逐字节一致。单族端点选取的词干数可由 0 变成 96，但实际改变仍为零；相同 576 词得到 365 字节 DFA。V3 保留了这条初审外推边界。Daciuk 等 §2–3 给出的判据是可达状态右语言互异，正适合这里的部分无环接受器；其结论涉及状态最小性，具体磁盘大小仍须实测。[Daciuk 等原文](https://aclanthology.org/J00-1002.pdf)

我独立下载 CMUdict 修订 74790861f652b15e4ac49015a90074ad62a27690 的 cmudict.dict。上游 SHA-256 为 81917843c7f44ce2b094ac63873c2c7a4cf802040792c455ba3ca406891c3d22。运行 `python -B sample_cmudict.py /tmp/lit-f706/upstream.dict`，重建样本散列 d03172f6c4331f7fb59537bb0f32319a966006a60670e5a99230081cbcfa0d50，cmp 与发布样本相同。[固定版本上游数据](https://raw.githubusercontent.com/cmusphinx/cmudict/74790861f652b15e4ac49015a90074ad62a27690/cmudict.dict)

## 真实词表、打乱对照与解释

用 `lexicon.py build` 和 `lexicon.py audit --minimal` 从样本写出和重读两个索引。8,192 个词的 trie 和 DFA 分别为 401,071 与 143,930 字节，后者核对 8,809 个可达状态。运行 `python -B real_study.py /tmp/lit-f706/v3-cmus --repeats 1`，输出 files.csv 对比存档逐字节一致。每份语料两种索引各验证 16,384 个查询，8,192 个命中。真实语料节省 64.11%，三个逐位置等边际对照分别为 54.54%、54.35%、54.51%；任一对照达到或超过真实组就会反驳逐对假设。

打乱还改变 trie 分母，三份对照的 trie 均高于 477 KB。正文正确说明该差值同时包含前缀、后缀及内部相关性的影响，不能量化自然语言的纯词尾效应。本次终验复核了文件与成员关系，未重复估计五轮系统墙钟时间。原报告把时间限定于所记环境。初审无未结意见，本职责终验通过。作者 /root/p04。
