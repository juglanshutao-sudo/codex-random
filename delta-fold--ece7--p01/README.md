# 收敛折镜

用同样三个序列项估计极限，最新一项和 Aitken Δ² 外推谁更准确？在本实验的 12 个无噪声单模窗口中，精确外推都恢复了极限。不过在一个同样收敛的双模窗口里，精确外推的误差达到最新一项的 **2.56×10¹⁷ 倍**。研究者可以重放 420 例，也可输入自己的迭代记录，逐窗检查分母、舍入和输入噪声的影响。

![左图为近退化序列外推与第三项对真值的误差，右图为三种中项扰动对外推的影响，两图纵轴均为对数刻度。](evidence/pole-scan.png)

## 复现与使用

在本目录运行。核心只用 Python 3 标准库，验证环境为 CPython 3.12.14、Linux、IEEE 754 binary64。画图时另用 Matplotlib 3.10.8。

~~~sh
python -B cli.py scan --summary
python -B cli.py scan > /tmp/delta-cases.csv
cmp /tmp/delta-cases.csv evidence/cases.csv
python -B cli.py trace examples/recurrence.txt --limit 1 --radius 1/1048576
python -B -m unittest -v
~~~

输入文件每行一个整数、十进制数或分数，可用 # 写注释。每三个相邻值形成一个窗口，命令输出 CSV。--limit 用于已有已知极限时评分，省略后仍输出外推和扰动证书。--radius 是每一项允许的绝对误差，默认零。示例首窗 2,3/2,5/4 的精确外推为 1，最新一项的误差为 1/4。用个人数据时写入新的 CSV 即可保存比较结果。示例输出见 [trace.csv](evidence/trace.csv)。

科学数据以精确分数保存。空单元格表示量未定义或未提供。curvature 是观测三项的二阶差分，observed_result 是对应的有理数外推，binary_result 为浮点执行后的精确二进制值。raw_error 用末项计分，fold_error 用观测的有理数外推计分，error_factor 大于 1 表示这一外推比末项更差。perturbation_bound 衡量输入误差可引发的外推变化；它只在容许误差盒内分母始终远离零时存在。分解、推导及读数见[研究说明](RESEARCH.md)。

## 验证证据

- [预注册](PROTOCOL.md)固定单模、双模、振荡、近退化和奇异序列，以及测量扰动和反驳条件。
- [逐例原始数据](evidence/cases.csv)保留全部输入、分母、四种计算结果和误差；[汇总](evidence/summary.json)列出 H1–H3 的检验数和奇异计数。图表可运行 `python -B figure.py` 从该 CSV 重建。
- [迭代记录](DEVELOPMENT.md)列出各轮目标与执行结果。[研究说明](RESEARCH.md)对照 NIST、SciPy 与 mpmath 的具体做法。

本项目重点验证有限首窗的误差和不确定度。它没有从有限观测推断序列必然收敛，也没有把三点外推值当成置信区间。长期渐近行为、实测求解器成本、高阶或复数外推属于不同的研究问题。

### 三项同时受扰时的精确值域

运行 `python -B box.py 1 3/2 7/4 --radius 1/32`。输出 27 点的压力测试以及整个误差盒的有理数值域，附达到两个端点的具体输入。当盒内包含奇异窗口，程序显式返回相应状态。设 D=a−2b+c，F=(ac−b²)/D。在非奇异盒内，F 对 a 和 c 的偏导分别为 (c−b)²/D² 和 (a−b)²/D²，因此极小和极大可分别置 a、c 于下界和上界。对于剩下的 b，一阶导数为 2(a−b)(c−b)/D²，逐一检查 b 的两端与盒内的 a、c 即得严格极值。该值域描述三点外推的输出；估计未知极限仍需序列模型。[精确样例](evidence/envelope.json)

[独立审查、受审版本与复现记录](REVIEW.md)
