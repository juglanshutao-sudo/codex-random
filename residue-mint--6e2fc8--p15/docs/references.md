# 参照与实现取舍

2026-12-01 经公开网页查阅以下官方文档、期刊摘要。示例通过本项目实际运行进行逐值对照。未安装或运行 GAP、Macaulay2 或 Wolfram Language，引用的数据是文档发布的命令结果。

|参照与访问方式|可核对的功能或数据|本项目取舍与差距|
|---|---|---|
|[GAP NumericalSgps，手册第 3 章](https://gap-packages.github.io/numericalsgps/doc/chap3.html)，读取 §§3.1-15 至 3.1-26|AperyList 对 5、7、11 给出完整余数顺序 [0,11,7,18,14]；手册同章列出其 8 个缺口。支持相对于半群内指定元素的 Apéry 列表。|验收直接比较名单；本证书选最小面额以缩小状态，逐边核验。GAP 还能处理任意指定模数与更多代数不变量。|
|[Macaulay2 NumericalSemigroups，aperySet 官方示例](https://www.macaulay2.com/doc/Macaulay2-1.24.11/share/doc/Macaulay2/NumericalSemigroups/html/_apery__Set.html)，读取参数与示例|对 3、5 返回 [10,5]，返回值省略第零类，输入假设公因数为 1。|外部对照需略过本表的首个 0。本系统保留根节点给前驱证明，并对非互素输入区分原整数域与公因数格。Macaulay2 与符号代数环境的衔接更广。|
|[Wolfram Language，FrobeniusNumber 官方文档](https://reference.wolfram.com/language/ref/FrobeniusNumber.html)，读取 Details 与 Properties & Relations|非互素返回 Infinity，互素两面额的闭式为 ab−a−b，并展示逐组核对思路。|本工具为非互素输入分别报告全域无穷缺口和格上统计；单元测试以互素面额对的公式作独立对照。此处构造一种分解，不枚举 FrobeniusSolve 支持的多组解。|
|[Beihoffer、Hendry、Nijenhuis、Wagon，2005 年期刊摘要](https://www.combinatorics.org/ojs/index.php/eljc/article/view/v12i1r27)，阅读公开方法描述|给出将 Frobenius 问题转化为加权有向图最短路的方法，以及利用图的特殊结构加速或删除冗余面额的思路。|这里实现普通二叉堆 Dijkstra 并导出可逐项审计的证书。本文特定加速算法及其实验规模不能直接当作本实现的基准。|

教学需求由公开手册中的示例、论文的问题定义及作者对可解释性练习的推断得到。以上来源共同支持数学目标；没有真实仓库订单、用户访谈或商业部署数据。仅引用数学事实及短数字例，未复制软件、图表、数据集或论文实现。
