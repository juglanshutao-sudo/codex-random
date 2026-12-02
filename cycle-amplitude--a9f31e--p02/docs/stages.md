# 实验版本与复验

## 运行条件补记

初始 PROTOCOL.md 的 SHA-256 为 ab82c9811283a2b7ca318a5db1ac7b9db1c4651f9b98f5cbbb5fbdca4f4d49be。V1 的 experiment 对每条载荷调用 measured(values,step)，该签名的默认原点为 0 MPa。原点未在初始文字约定中单列，它是执行代码固定的条件。H1/H2 的门槛及截至 V1 的主实验结果均按该实现解释。[初始约定](../PROTOCOL.md)

## 各阶段的目标、实际变化、证据与剩余问题

|阶段|目标|实际工作与变化|验证结果|当时仍需处理|
|---|---|---|---|---|
|V0|有限历史端点和嵌套循环能否按同一政策结算|实现基于栈的计数，加入来源明确的公开七行数值算例与随机总变差检验|七条范围、均值、权重、端点全部匹配；5 项测试通过|尚需原始数据、完整配对实验与重新运行入口|
|V1 · 5fa53f30da|把刻度对照做成可复现实验包|实现离线 CLI、稳定压缩的合成载荷、覆盖 72 条记录的 1296 条指标、全案例矩阵及图|主条件通过数 24、24、22；三名独立评审复核方法、结论或重跑数据|评审发现半格附近高精度输入被默认十进制上下文提前舍入，及主实验原点说明缺失|
|V2|关闭两项独立发现，保证细刻度仍可正确定位|用 Fraction 在有理数域判定最近偶数码，按数据精度重建非零原点，输入分析的应力跨度和均值扩大算术精度，矩阵负向分箱作精确整除；另写本页补记主实验原点|修复前新增两项测试均失败，修复后 7 项通过。主实验重新生成的 8 个文件逐字节相同，包括原始载荷与逐条结果|需由独立评审在修正版本复验；需量化原点反例的普遍程度|
|V3|检验改变测量零点后，同一记录的误差方向是否稳定|新增独立读取归档载荷的四原点扫描和 288 行配对指标；主图改用带多个数值刻度的线性纵轴|仅把原点由 0 改为半格，漂移的 24 条记录均从超过 1% 的高估转为超过 1% 的低估。重新生成原点数据与表格逐字节相同|结果受既定载荷生成模型与有限记录半循环处理的限制；独立签核见评审记录|

[V0 实测](../evidence/v0.txt) · [V1 源码指纹](../evidence/v1-code.sha256) · [V2 修复前](../evidence/v2-before.txt) · [V2 修复后](../evidence/v2-after.txt) · [主实验复跑文件哈希](../evidence/v2-reproduction.sha256) · [V3 原点对照汇总](../evidence/grid-origins.txt)

## 核验命令

在项目根目录用 Python 3.12.14 运行。核心实验只需标准库。V1 源码哈希用于检查该冻结版本，当前实现的哈希见 evidence/revised-code.sha256。

```sh
python -B -m unittest discover -v
python -B cycle_lab.py experiment --out rerun
diff -rq results rerun
sha256sum -c evidence/v2-reproduction.sha256
python -B sensitivity.py results/histories.csv.gz rerun-origins.csv
cmp evidence/grid-origins.csv rerun-origins.csv
```

复验位置及独立人员：[实现与配对指标](reviews/p01.md) · [独立复现与半格反例](reviews/p03.md) · [文献及原点反例](reviews/p04.md)。
