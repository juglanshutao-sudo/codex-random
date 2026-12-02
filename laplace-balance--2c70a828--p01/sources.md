本次数值实验的参照。2026-12-02 使用网页检索直接读取官方文档。数据自行计算。

* mpmath 1.3.0 数值反演文档的 Stehfest 章节列出实轴节点、阶乘权重和精度随阶数增长的策略，还提供 de Hoog 复平面路径。实际运行 checks/reference.py 在12个函数×时间组合上得到60个同阶结果以及12个独立复平面结果。mpmath 的 degree 会自行调工作精度，因此同阶比较要用精度相关容差，不能把输出位数都当作准确位数。库为 BSD-3-Clause，非必需的参照重算工具。https://mpmath.org/doc/current/calculus/inverselaplace.html#gaver-stehfest-algorithm
* AnaFlow 1.2.0 在线 API 提供数组输入、正实时间校验和可选偶数 bound，默认12；文档提示超过20时不稳，给出常量变换1/s的单位自检。项目应展示这样的经验界为何随函数和精度改变。这里只读取文档与数学公式，没有复制其代码或数据。https://geostat-framework.readthedocs.io/projects/anaflow/en/stable/api/anaflow.tools.laplace.stehfest.html
* NIST DLMF §1.14(iii) 的指数平移与变换求导公式给出 t exp(-t) 对应 1/(s+1)^2，§1.14 的变换约定固定符号；解析对用于所有工作精度的独立真值。项目目前只针对指定受控模型，无法宣称处理 DLMF 的一般函数类。https://dlmf.nist.gov/1.14.E23
* 附：标准库 fsum 精确跟踪浮点部分和以改善累加，它无法恢复每项在系数转换或变换求值时已经丢失的位。朴素实验务必显式用 += 循环，使不同 Python 版本中 sum 的改动不影响定义。https://docs.python.org/3/library/math.html#math.fsum

mpmath 的可选复算采用 75 位外部上下文与 degree=50 de Hoog。对照 3 种函数、t=0.25,1,4,8，最大绝对误差 5.3450712187522e-45；t=8, N=40 的高精度近似误差为 exp(-t) 7.33154e-13、t exp(-t) 5.22796e-13、sin(t) 1.23536e-3。这些数已用于候选阶段的可行性检查，正式实验需要把未见的新时点固定为验证集，相关假设再运行，避免把已观察的控制点伪装成盲测。
