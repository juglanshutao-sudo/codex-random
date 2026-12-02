# 使用的资料与许可

2026-12-01 读取以下资料。实现由项目作者使用 Python 标准库编写；模型在随附的 GUM 派生训练集上本地训练。项目不依赖 NLTK 或 spaCy，也未将论文或其程序收入仓库。

|实际查阅|对照能力|本次实现与差距|
|---|---|---|
|[NLTK Punkt API](https://www.nltk.org/api/nltk.tokenize.punkt.html)，阅读目标域训练说明、debug_decisions、span_tokenize 与闭标点对齐|用可追踪候选解释疑难句点；领域差异会影响既有模型|输出半开源偏移、原文、特征贡献和复核队列；训练需要已标注语料，缺少 Punkt 的无监督自适应|
|[spaCy SentenceRecognizer](https://spacy.io/api/sentencerecognizer)，阅读 senter、Token.is_sent_start、Doc.sents 与配置说明|单独训练句界组件，让按句消费文本的下游取得稳定句段|权重保存/重载、单篇导出确定偏移；按标点构造候选，不能在任意 token 前提出句界|
|[Kiss 与 Strunk, 2006，pp. 485–487](https://aclanthology.org/J06-4003/)，读取论文 PDF 方法和算例|缩写、首字母与句末共用句点，内部句点和短词提供证据；论文比较多种基线|局部词形、内部点、左右语境参与监督学习，并以两条规则比较；本项目未复现原无监督方法和 11 种语言实验|
|[UD English GUM r2.16](https://github.com/UniversalDependencies/UD_English-GUM/tree/r2.16)，读取数据说明、许可、文档元信息和标注行|按源文档保留句界和归属，用真实新闻、庭审与演说测量错误|只导入三个体裁的指定划分，重建后的字符索引属于本项目分发的文本；没有标注和复核未覆盖领域|

## 分发文本和权重

Amir Zeldes (2017), “The GUM Corpus: Creating Multilayer Resources in the Classroom”, *Language Resources and Evaluation* 51(3), 581–612。感谢 Georgetown University Multilayer Corpus 标注者与原始文稿作者。[项目与标注者](https://corpling.uis.georgetown.edu/gum/) · [树库](https://github.com/UniversalDependencies/UD_English-GUM/tree/r2.16)

随附的 GUM 派生 JSONL、相应模型权重及含留出文稿摘录的计分输出按树库的 **CC BY-NC-SA 4.0** 提供。每行的 `author` 和 `url` 保留了原始文稿的作者与来源。原树库另列各类底层文本的许可；本分发保留树库级别的非商业、相同方式共享与署名条件。转换包括筛选体裁、删除 token 和其他语言学标注、以空格合并句子、生成字符偏移；训练所得数值随模型分发。[树库许可副本](data/UPSTREAM-LICENSE.txt) · [完整法律条文](https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode)

数据生成不需要下载才能复验模型。若要由上游重新提取，相应文件是 [train](https://raw.githubusercontent.com/UniversalDependencies/UD_English-GUM/r2.16/en_gum-ud-train.conllu) 和 [test](https://raw.githubusercontent.com/UniversalDependencies/UD_English-GUM/r2.16/en_gum-ud-test.conllu)。原始 SHA-256 分别为 `4c00aca285e0f3845bd811dd1fb61a67322bebf5d0317af005d774d167f50c52` 与 `fe95c0e744f81cdf2a307ce522604ecc05cd359c7c6d1abaa3a46c85d024f34c`。用 `python3 tools/import_gum.py 上游文件 输出.jsonl` 转换两次，与 `data/train.jsonl` 和 `data/holdout.jsonl` 对比。

排练例稿、回灌示例中的编辑决定、测试小样和程序为本项目原创。核对资料采用本地文档、PDF 文本抽取、Python 标准库训练与 unittest。没有载入通用大模型、云接口或外部托管推理。

V3 独立文档检验新增同一 r2.16 版本的 [官方 dev 划分](https://raw.githubusercontent.com/UniversalDependencies/UD_English-GUM/r2.16/en_gum-ud-dev.conllu)。原文件 SHA-256 为 `581997015a2d878ad49619032d265a9753e1b6b03d75ca18b04a00bb9ee8991d`；以同一转换器生成 `data/independent.jsonl`，SHA-256 为 `1a32dccaf27c957922ba61b818c7ef607aa14bc7103eafd6e93fb6415ba610df`。此文件、扩展模型和含原文摘录的 `evidence/v3.json` 沿用上述 CC BY-NC-SA 4.0。玻璃温室简讯为原创。
