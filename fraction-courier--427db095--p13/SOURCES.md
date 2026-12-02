# 三个参照的实际查阅

查阅日期均为 2026-12-02。只用了下列文献所述算法和数学例题。仓内源码、示例程序和说明由本项目编写，未引入外部库、第三方源代码、图表或论文副本。

|参照与查阅层次|参照的能力与实测关联|本项目边界与差距|
|---|---|---|
|J. H. Conway, *FRACTRAN: A Simple Universal Programming Language for Arithmetic* (1987)，实际阅读原文首节执行定义与 PRIMEGAME 示例。[论文 PDF](https://gwern.net/doc/cs/computable/1987-conway.pdf)|按原有次序寻找使乘积为整数的首项；找不到即停。raw 只接收分数表与正整数并重放每次成功乘法。|本项目以两个非负计数器的编译教学为范围，未重现文中的通用程序目录。论文标注 Springer 版权。|
|D. Larchey-Wendling 与 Y. Forster, *Hilbert’s Tenth Problem in Coq* (2019)，实际阅读 §6.2 及 §6.3 的质数展开、Lemma 19 与 Theorem 18 附近的自环处理。[论文 PDF](https://drops.dagstuhl.de/storage/00lipics/lipics-vol131-fscd2019/LIPIcs.FSCD.2019.27/LIPIcs.FSCD.2019.27.pdf)|指令指针占独立质因子；DEC 的非零分数先于零分数；原地跳回时指针约去会使规则越过指令边界。V0 重现该错误。本编译器给每个目标多分配中转质数。|论文通过预处理自环得到归约并在 Coq 形式化。此处使用统一的两微步跳转，检验限于程序不变量和有限执行。论文许可 CC BY。|
|Daniel Sanchez 与 Jan Mangaldan, *Fractran*，实际阅读 Wolfram Function Repository 的 Details、FRACTRAN-1 定义、Basic Examples 第一项与解码式。[函数文档](https://resources.wolframcloud.com/FunctionRepository/resources/Fractran/)|其单分数 3/2 将 2 的指数搬入 3 的指数。独立 raw 模式用等值的未约分 6/4，复演输入 2⁴3⁷，四步到 3¹¹=177147。|文档区分 FRACTRAN-1 与带行号跳转的 FRACTRAN-n。本项目支持前者，未调用 Wolfram 云端，也未复用其 Notebook 源码。|
