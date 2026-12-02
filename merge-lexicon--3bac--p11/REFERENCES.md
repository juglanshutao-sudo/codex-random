# 资料、现成工作流和取舍

核读日期 2026-12-02。以下源码和教材仅供比较，未作为运行依赖或随项目再分发。短语频次示例依第一项教材注明出处。

|资料与实际查阅项目|观察到的做法|本项目的取舍和保留差距|
|---|---|---|
|[Hugging Face LLM Course，第 6 章 BPE](https://huggingface.co/learn/llm-course/chapter6/5)。读了五个词的带权例子、compute_pair_freqs、merge_pair、tokenize 和并列频次说明。|课程让学习者把语料拆词、累计词频、逐轮选相邻对，再预测新词的切分；文章指出示范的首次遇到优先规则可导致与库的训练结果不同。|把同一练习变成可保存的模型，实测前三轮的字符串和计数完全对应。对训练词序无关的并列情况用两个整数 ID 排序。这里的单字节保底和空白边界与课程后段的 GPT-2 预切分不同。|
|[OpenAI tiktoken 0.12.0 教学实现](https://github.com/openai/tiktoken/blob/0.12.0/tiktoken/_educational.py)。阅读 bpe_train、bpe_encode、visualise_tokens 与 decode_tokens_bytes。|先放入全部 256 个字节；编码时查最低 rank 相邻组合。彩色打印中，半个 UTF-8 字符可能显示为替换符。|每个片段保留完整 hex 及半开字节范围，UTF-8 不完整时 text 为 null。解释记录内部合并节点，以及训练时的计数。没有复刻模型专用正则、特殊 token、已有模型词表或 Rust 后端。|
|[Rico Sennrich 等，subword-nmt 学习器](https://github.com/rsennrich/subword-nmt/blob/master/subword_nmt/learn_bpe.py)。阅读 get_pair_statistics、replace_pair、update_pair_statistics 及 learn_bpe 主循环。|统计表按词频加权，记录哪些词含某对；局部修正重叠上下文计数；达到最小频率时停止；0.2 使用词尾标记并有专门的字节模式。|本项目区分所有相邻命中与实际互斥替换。空白本身可还原。优先追求小语料可审计性，训练每轮重算所有不同词；没有大语料统计剪枝、多进程或机器翻译词尾约定。|

## 为什么做这个工具

课程的练习与教学版 tiktoken 的 train_simple_encoding 分别展示了手算新词和真实训练后逐步打印 “hello world” 的工作流。可以直接观察到学习者需要从语料一直走到新句子的分词。我们的推断是，实验时能定位某一字节、追溯有关合并、看到保留字节在陌生语种中的代价，会比只看到 ID 更便于定位误解。没有采集用户访谈或推断市场规模。

本次实际读取的原文 SHA-256 为 hf.mdx 的 b602b7ee272c0b70723ebe8eaa29423d62c866882389eb7921e75dd26ee94acb，tiktoken 教学代码的 4d414ea7c43dd568eb4ef18a842344cab86dbdaf365257a75df84fcbdcd2ed54，subword-nmt 学习器的 5f897d9bbd6f34b68175accca2cb912825125adfcafcac4b9fc386271d208701。后者及课程的主分支会持续变化。
