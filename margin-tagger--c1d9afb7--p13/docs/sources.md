# 数据卡与参照

## 数据来源和再分发

随包保存 UD English Atis r2.15 的三个官方划分、上游说明及许可。固定提交为 `2576468e38f0435fc1b1c6e9c496275ed659324c`。语料作者为 Aslı Kuzgun、Neslihan Cesur、Olcay Taner Yıldız，得到 Starlang Software 支持。数据来自人向航空信息查询系统问询的转写，UPOS 是人工标注。项目仅对原始 CoNLL-U 字节做 gzip 压缩，逐文件解压后 SHA-256 在 data/SHA256SUMS。随包权重与源自语料的实验产物依 CC BY-SA 4.0 再分发。项目原创代码依 MIT 授权。演示问句和复核决定由项目作者编写。[上游固定版本](https://github.com/UniversalDependencies/UD_English-Atis/tree/2576468e38f0435fc1b1c6e9c496275ed659324c) · [许可](https://creativecommons.org/licenses/by-sa/4.0/) · [原许可说明](../data/LICENSE.txt)

上游 README 的训练集计数写为 4224。固定提交的训练文件按实际非空句和连续整数词编号读取，得到 **4274 句，48655 词**。开发、测试文件分别为 572、586 句。训练只取整数词的 FORM 和 UPOS，跳过多词范围、空节点，不读取 lemma、形态标注或依存头。不同的 CoNLL-U 语料若缺少 UPOS 或整数编号不连续，程序报出位置。[上游 README](../data/README.md) · [UD 数据说明](https://universaldependencies.org/treebanks/en_atis/index.html)

## 研究参照与需求

| 查看对象 | 对本项目的具体影响 | 产品边界或差距 |
| --- | --- | --- |
| INCEpTION 的 POS 推荐示例与使用手册 | 示例让标注者查看词性建议、接受或更改标签，手册提供最接近建议的分差。我们的工作表保留原建议，单列记录人工决定，小分差队列显示句内位置。 | 面向单人离线批处理。未实现在线协作、点击式审阅或后台持续学习。 |
| NLTK 的 PerceptronTagger API | 参照其训练、保存、重新载入、贪心解码的公开行为，独立实现稀疏参数、确定性并列裁决与训练步平均。 | 只预测 UPOS，未采用 NLTK 预训练参数，也未训练其词典捷径。 |
| Collins 2002 的感知机序列训练论文 | 参考利用标签历史和平均参数的方法。项目对局部预测错误逐词更新，用小样本实验实测泛化。 | 论文有整序列判别训练。此工具使用贪心前史，不提供全句 Viterbi 或论文的复现分数。 |
| Universal Dependencies English Atis | 人工标注和官方划分提供同一主题下的训练语料及留出对照。 | 机票查询模板密集，单一英语域，不能推断通用英语准确率。 |

原始参照：[INCEpTION 的 POS 标注工作流](https://inception-project.github.io/example-projects/recommender/) · [INCEpTION 用户手册](https://inception-project.github.io/documentation/latest/user-guide) · [NLTK PerceptronTagger](https://www.nltk.org/api/nltk.tag.perceptron.html) · [Collins 论文](https://aclanthology.org/W02-1001/) · [UD English Atis](https://universaldependencies.org/treebanks/en_atis/index.html)

上述需求依据来自公开工具和真实标注项目的文档。本项目尚无独立标注员计时实验，未测量人力节省量。
