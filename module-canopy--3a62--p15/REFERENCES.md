# 实际查阅的参照与需求证据

下列原文在 2026-12-03 UTC 经网页检索工具打开。此项目的程序、示范图、oracle 及测量由本项目编写。未引入外部软件、论文图片或基准数据。下游授权沿用各来源，未将引用材料重新授权。

|来源与访问方式|核读部分及采用的检验|项目的实际差距|
|---|---|---|
|Habib 与 Paul，Computer Science Review 4(1)，2010，41–59；打开作者托管 PDF。出版社论文，仅作引用。 [论文](https://www.irif.fr/~habib/Documents/HP10.pdf) · [DOI](https://doi.org/10.1016/j.cosrev.2010.01.001)|第 2 节 Definition 5 与 Observation 1 给出外部 splitter 及其在任何包含模块中的必然性，是最小点对包论证的基础。完全图有指数多模块，是明确的边界样本。|研究总结多种次二次、线性算法。这里用有界枚举换取逐子集的可核验结果，未实现其中的线性算法。|
|SageMath Reference Manual，Graph Theory，打开官方 Modular Decomposition API 手册。SageMath 项目采用 GPL；本项目未复制代码。 [模块文档](https://doc.sagemath.org/html/en/reference/graphs/sage/graphs/graph_decompositions/modular_decomposition.html)|查阅 check_maximal_modules、permute_decomposition、md_tree_to_graph 和八面体手册例子。手册的 md_tree_to_graph 对素节点可传入生成器，默认用相同阶数的路径。取手册的八面体孩子对 (2,3)、(1,4)、(0,5)，逐组核验在串联根下均为并联对。|Sage 提供多算法与随机树检验。这里只支持无向简单图的小型 JSON 工作流。保存每个素商的实际邻接可以从命名证书还原同一张图。没有安装或运行 Sage。|
|Jonas Spinner，A Practical Evaluation of Modular Decomposition Algorithms，KIT，2024；打开评估库 README。仓库主项目 MIT，其引用实现各有来源。 [库与示例](https://github.com/jonasspinner/modular-decomposition) · [论文](https://doi.org/10.5445/IR/1000170363)|README 展示多种实现、相同数据的相对时长评估，并以 4 顶点路径断言素根。我们用相同 P4 核对根类型，以相同 P5/C5 标签测试保存商边的收益。|该项目有 C++/Rust 算法及真实图性能评估。此处没有运行该库，未从孤立计时推出算法排名。|
|Sage 用户 Acksl，2018-03-05；打开原始报告与已关闭的维护工单。只概述故障及最小数据。 [用户报告](https://ask.sagemath.org/question/41398/error-with-is_prime/) · [维护工单 #24898](https://github.com/sagemath/sage/issues/24898)|原始记录展示 Sage 8.1 对 27 个整数标签的图求素性时在叶子重标号处抛出 KeyError。维护者给出只有标签 1、2 的例子，工单记录在 8.2 里修复。|这是历史故障。本文推断可交换的具名证书有助于核对叶子身份；没有对当事人做访谈。27 顶点超出本项目上限，仅将最小二点样例转换为本工具的字符串标签格式，并另测乱序和 Unicode。|

## 相同输入上的信息损失

参考 Sage 文档中生成“具有同一树形的图”的接口，比较两种存储内容。在相同的五个标签上选择 P5 和 C5，两者的树均为「素根，顺序相同的五片叶」。若只留节点类型和孩子，两证书相同。保存商边后，verify 能指出 P5 缺少 0–4。两图均小到可以手算，此对照只检验逐标签重放的必要信息。运行 `python3 -B -m unittest -v test_canopy.CanopyTests.test_kind_only_baseline` 即可复验。

## V3 实现定位与实跑对照，2026-12-03 UTC

重新查阅 Habib 与 Paul 的原文第 2 节 Definition 6、Definition 7、Lemma 3 及邻近的分解定理。连通分量或补图连通分量直接构成对应的极大模块划分；素商上的非平凡真模块不存在。这支持本版的连通分解与点对包分类。我们的实现仍有多项式的点对代价及 128 点上限。[原文 PDF](https://www.irif.fr/~habib/Documents/HP10.pdf)

从 GitHub 原始归档取得 Apache-2.0 的 mogproject/modular-decomposition，固定提交 6ad0a8165a5aec032391b1e81db27085a5ef6c22，源码 tar.gz SHA-256 为 bd3b671fb2ee779747cebd97cb7a02c1c0a807b85044dd4271865b99446cb1cf。实际用 Python 3.12.14、NetworkX 3.5 和 NumPy 2.3.5 调用该版本的 linear 求解器。以每个孩子的最早输入顶点规范化孩子顺序，从输入边交叉检查外部算法所给孩子之间每一个顶点对，再重建其商边，与本工具整棵具名证书比较。八例均一致。本机测量记录的是本工具分解及重开验证的耗时。外部库仅在指定 --external 的比较脚本中使用，产品本身仅需标准库。[固定版本代码](https://github.com/mogproject/modular-decomposition/tree/6ad0a8165a5aec032391b1e81db27085a5ef6c22) · [比较脚本](evidence/scaling.py) · [原始结果](evidence/v3-scale.csv)

外部复现时，将固定提交源码中的 src/main/python 放到 PYTHONPATH，使用装有上述 NetworkX 和 NumPy 的环境运行以下命令。

```bash
PYTHONPATH="/path/to/modular-decomposition/src/main/python" python3 -B evidence/scaling.py --external
```
