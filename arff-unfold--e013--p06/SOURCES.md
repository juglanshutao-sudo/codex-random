# 需求、参照与样本

2026-12-02 查阅官方资料并用本机解析器复现；2026-12-03 验证交付。数据整理者的具体情境是把训练数据交给只读 CSV 的同事。接收者既要看到真实标签，又要查明每一列的空值和补值数。

**直接观察。** Weka 的使用者 FAQ 专门回答了为什么某些名义或字符串值从稀疏实例中消失。[FAQ](https://waikato.github.io/weka-wiki/faqs/why_am_i_missing_certain_nominal_or_string_values_from_sparse_instances/)

**现有做法与推断。** OpenML 对稀疏 ARFF 使用坐标表示和名义编码。scikit-learn 可把编码和标签表分别交给调用者。本机参考实验将同一批输入分别读成密集表、逐行字典和坐标表，前两种显式来源在密集化后重合。由此推断，在 CSV 交接情境中随附每格来源和列字典可以省去重新定位稀疏条目的工作。本次需求证据来自公开 FAQ、接口文档和实测，没有访谈或用时研究。[V0 输入](evidence/probe.arff) · [实测记录](evidence/v0-reference.txt)

| 实际打开的参照 | 查阅位置与具体能力 | 本项目的选择与差距 |
|---|---|---|
| [Weka stable ARFF](https://waikato.github.io/weka-wiki/formats_and_processing/arff_stable/) 和 [ArffLoader](https://github.com/Waikato/weka-3.8/blob/master/weka/src/main/java/weka/core/converters/ArffLoader.java) | 读 Header、Data、Sparse 章节及读取器检查递增索引的分支；用 FAQ 核对名义零取第一个枚举、显式缺值用问号 | 顺序、默认值及索引检查以此为据。Weka 还支持时间、字符串、关系及权重，本工具遇到这些声明或行即报错 |
| [OpenML Python，OpenMLDataset](https://github.com/openml/openml-python/blob/main/openml/datasets/dataset.py) | 检查 _get_arff 与 _parse_data_from_arff。稀疏路径选择 COO 和名义编码，再转 CSR；坐标记录仅覆盖实际条目 | 展开时从全部声明确定列宽、从原文件确定实例数，因此尾部空行、全默认列均保留。当前工具处理本地文件，OpenML 的下载、缓存与矩阵分析仍由其客户端承担 |
| [scikit-learn，fetch_openml](https://scikit-learn.org/1.8/modules/generated/sklearn.datasets.fetch_openml.html) | 查 parser、as_frame、categories。自动解析稀疏文件时走 liac-arff，分类词典用索引解释数值。另实际运行其内置解析器的三种表示 | 文件交接直接输出原标签和有序词典，同时保留显式和隐含来源。程序不提供模型训练或稀疏矩阵接口 |

最容易误判的三处是尾部全默认行没有任何坐标、重排枚举会更改所有缺省值，以及名义标签本身可能含问号或逗号。V0 比较真实解析器结果，V1 用独立原始编码和本地构造的边界案例验证。高维度导出成本仍依赖实际数据分布。

## 公开样本及许可

`examples/lenses.arff` 来自 J. Cendrowska (1987), *Lenses*, UCI Machine Learning Repository，DOI 10.24432/C5K88Z。按 CC BY 4.0 随附的改编选取原始 24 条中的前 8 条，保留 ID，把名义代码译为标签、重排 fit 的声明为 none/soft/hard，并省略每列首值以提供稀疏输入。原始每行包括 ID、年龄、处方、散光、泪液产生率及类别，不含缺值。源文件第 1 至 8 行是测试的独立对照。该数据记录的是公开教学样本。[UCI 元数据与作者](https://archive.ics.uci.edu/dataset/58/lenses) · [原始数值](https://archive.ics.uci.edu/ml/machine-learning-databases/lenses/lenses.data) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

`examples/monitor.arff` 和 `evidence/probe.arff` 为项目原创构造，专门覆盖缺值、引号和显式/隐含来源。转换器和测试为独立实现。Weka、OpenML 和 scikit-learn 的代码均未随附。运行时仅用 Python 标准库。可选参考探针使用本机已安装的 scikit-learn 1.8.0（BSD-3-Clause）和其内置 liac-arff 2.4.0（MIT）。[scikit-learn 许可](https://github.com/scikit-learn/scikit-learn/blob/main/COPYING) · [liac-arff 许可](https://github.com/renatopp/liac-arff/blob/master/LICENSE)
