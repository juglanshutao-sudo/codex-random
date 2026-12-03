# P04 V1 · 独立文献与假设审查

审查者 /root/research_literature，提交 4d3fffbdfbd83016a69ea8d0c1f94649fe524d7a，单项目 git blob 快照，Linux CPython 3.12.14，NumPy 2.3.5。盲看图时，两面板分别显示同预算下的收缩过程，残差早于误差与界越过阈值；图内没有声称等乘积就等于等墙钟时间。随后确认报告对上述成本边界的说明。

**需修正，合法高反射输入可以导致错误的达标结论。** 在空目录保存以下模型为 critical.json，运行：

```json
{"F":[[0.5,0.5],[0.5,0.5]],"rho":[0.9999999999999999,0.9999999999999999],"emission":[1,1]}
```

```sh
python3 cavity.py run critical.json --budget 1 --target 1.35e16 --out critical-run
```

输入反射率读成 float64 后为 1−2⁻⁵³。均匀腔解析解为 2⁵³，初始零向量已满足该目标。实际两法均返回 first_true=null、first_bound=1，reference=[2⁵⁴,2⁵⁴]、oracle_residual=0。产生差异的是浮点组装与求解 I−diag(ρ)F，其后再用同一算子报告的小残差也无法检测它。condition_inf 为 1.80e16。一般性舍入提示不足以避免用户在 JSON 里拿到错误的确定结论。验收应按输入浮点的准确值在均匀案例用解析解或充足精度的独立基准，使本例结果 first_true=1；对不具备可信度的其他基准应提供可机读的不确定性或拒绝给出确定达标值。若改以估计误差报告，必须防止原 true 字段在不确定数值上继续决定胜负。请保留常规五例结果。

**参照和归因。** Walker–Ni 页 1716 式 (1.1) 要求系数和为一，最小化多个残差的二范数，然后组合固定点映像。其与 GMRES 的关系带有无停滞等假设。文中对有限窗口、额外回退与算子调用成本的限制适切。COMSOL 手册采用离散视因子矩阵作用于辐射度向量计算照射量；案例里的同心球有互易、行和和解析几何因子。报告没有声称八节点网络来自真实几何。[Walker–Ni](https://users.wpi.edu/~walker/Papers/Walker-Ni%2CSINUM%2CV49%2C1715-1735.pdf) · [视因子定义](https://doc.comsol.com/6.4/doc/com.comsol.help.heat/heat_ug_theory.07.056.html) · [同心球参照](https://www.comsol.com/blogs/computing-view-factors-with-the-heat-transfer-module)

**额外独立基准。** 取同心球面积比 1:2 的两个区域，外面等面积拆成两片，观察对称子空间上的聚合响应。示意分配 F=[[0,.5,.5],[.5,.25,.25],[.5,.25,.25]]，rho=[.5,.75,.75]，E=[1,0,0]。外面内部的 .25/.25 是满足聚合约束的一个分配，不代表几何积分。手算 J=(10/7,6/7,6/7)。以此 JSON 和默认预算执行 run，实际为 [1.4285714285714284,.8571428571428572,.8571428571428571]，普通与混合首次过真实目标为 30/4。此基准可用来实质缩小与 COMSOL 解析例的差距。

**对协议的核查。** H1、H2、H3 有固定目标、预算、负控与明确的失败规则。第一个 Git 版本 10f8945e 已同时含协议和 V0 观测，先后仅能证明至正式 V1 以前。普通黑腔、固定预算删失与普通八片情形的论述成立。独立执行 python3 verify.py，通过 800 条记录；执行 python3 cavity.py run examples/strong.json --out strong-run，混合 first_residual/first_true/first_bound=15/21/21，普通三项均在 80 次内未达。五个预设设计的研究结果成立。其普适接口的高反射数值可靠性需复审后通过。
