# 真实编辑流程与方法参照

美国国家历史出版物与档案委员会对历史记录出版项目要求说明选材、编排、誊录、注释、索引方法。美国国会图书馆实际按篇号、篇名和作者组织《联邦党人文集》，例如第 32–36 篇的原编目用同一税收主题续题。两者构成本项目“编者需要从段落返回篇章、并可改题”的外部证据。此次没有访谈，未声称任何机构采用本软件。[NHPRC 出版项目申请第 4 项](https://www.archives.gov/nhprc/announcement/publishing.html) · [国会图书馆篇目](https://guides.loc.gov/federalist-papers/full-text)

| 实际查看内容 | 借鉴的具体做法 | 本次差距 |
|---|---|---|
| 阅读 Programming Historian 的 MALLET 教程，特别是 topic keys、document composition 和输出到电子表格的段落。[教程](https://programminghistorian.org/en/lessons/topic-modeling-and-mallet) | 导出逐段所有主题份额供筛选；让人给词组命名。 | 此处的 NMF 系数归一化后并无 LDA 的生成概率解释。本次未安装 MALLET。 |
| 阅读 David Mimno 的 jsLDA 公开页面，包括单击主题查看排序文档、词汇 specificity 及停用词交互的说明。[工具](https://mimno.github.io/jsLDA/) | 一张卡同时呈现主题词和高系数原段，优先让每条证据来自不同篇章。 | 当前 CLI 需要用户重训才会形成新主题；没有浏览器里实时删词后继续采样的交互。 |
| 阅读 scikit-learn 的 NMF/LDA 文本示例，核对 TF-IDF + Frobenius NMF 以及每个主题按权重展示词语的区别。[示例](https://scikit-learn.org/stable/auto_examples/applications/plot_topics_extraction_with_nmf_lda.html) | 在本机实际运行 1.8.0 的 TfidfVectorizer 与 NMF，增加可重开的 NNLS 投影和单主题比较。 | 仅英文段落，主题数由编者预设；未跨语域测量，也没有真值主题准确率。 |

上述三个外部页面均实际读取；在线 jsLDA 和 MALLET 教程的交互未实机执行。本项目的输入整理、分组防泄漏、代表段落选取、模型持久化、重开、编辑命名及基线评估均由本项目实现。
