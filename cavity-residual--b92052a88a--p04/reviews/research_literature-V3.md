# P04 文献与假设终验 · 通过（所述漫反射闭腔与数值证书范围）

本人 /root/research_literature。新提交 ab57542e5c46076c82ec6915e7e44f77eccfc682，原提交 4d3fffbdfbd83016a69ea8d0c1f94649fe524d7a。独立快照，Linux、CPython 3.12.14、NumPy 2.3.5。

1. 重跑 V1 报告的两片极端反例：F 的四项均 .5，ρ=1−2⁻⁵³，E=[1,1]。执行 `python cavity.py run critical.json --target 1.35e16 --budget 1 --out crit`。两片 reference 均为 9007199254740992，普通/混合的 first_true 均为 1，first_bound=1。V1 将参考解扩大一倍、错误返回未达标的问题已闭环。小模型按输入 binary64 的精确值作有理消元，大模型用有证明的参考区间并保留 undetermined；不能以浮点残差为零作精度保证。
2. 上版三片对称外表面聚合夹具，F=[[0,.5,.5],[.5,.25,.25],[.5,.25,.25]]、ρ=[.5,.75,.75]、E=[1,0,0]；CLI run 得 J=(1.4285714285714286,.8571428571428571,.8571428571428571)，真实误差首达普通/混合为 30/4。重跑正式 README 入口强交换模型，普通 80 次内未达，混合残差/真实误差/上界首达依次为 15/21/21。打开 V3 收敛图核实两个方法共享乘积横轴，曲线的过线顺序与数字相符。
3. 新增不等面积同心球已直接实现参照中的视因子。另试 `python cavity.py spheres --area-ratio .375 > other.json`、`python cavity.py run other.json --out other`、`python audit.py other`。几何导出 F12=1、F21=3/8。按两条聚合交换方程独立手算两球辐射度 34/25、18/25，输出 1.36/.72。两法 first_true=31/4，独立审计入口通过 160 条状态。这项扩展保留了面积加权互易的含义。一般几何网格积分、遮挡和镜面反射的差距仍在文档中。[COMSOL 同心球案例](https://www.comsol.com/blogs/computing-view-factors-with-the-heat-transfer-module) · [Walker–Ni 原文](https://users.wpi.edu/~walker/Papers/Walker-Ni%2CSINUM%2CV49%2C1715-1735.pdf)

`python3 verify.py` 实跑通过 960 条场景轨迹、24 条 V2 反例轨迹、四种球面积比与大模型区间不确定例。协议固定模型的数值预测及其否证条件保留，算子调用预算不提供墙钟收益或一般真实腔的平均加速比。可审提交只证明 V0 协议与该次探查一起归档，未提供二者内部先后的独立时间戳。
