# Projection Offset

给定起点和一组二维线性不等式，比较“找到可行点”与“找到最近可行点”的差距。两个迭代方法使用相同的输入和约束顺序，另以解析活跃集枚举作为独立基准。主要难点是区分可行与最优，并如实呈现近并行边界的预算耗尽。

## 运行

Python 3.10 或更新版本，只使用标准库。在项目目录执行下列命令。

```bash
python projection.py solve example.json > solve.json
python projection.py benchmark > benchmark.json
PYTHONDONTWRITEBYTECODE=1 python -m unittest -v
cmp benchmark.json evidence/benchmark.json  # 在相同 Python 与数学库环境下
```

每条约束 `[a,b,c]` 表示 `a*x+b*y<=c`。输入也支持标准输入，执行 `python projection.py solve - < example.json`。可以指定 `--sweeps` 和 `--tolerance`。自定义预算输出 `nonregistered_parameters` 以保留实验预定参数的含义。

JSON 提供二进制浮点轨迹、输入的精确有理数表示及参考结果。每轮记录点、归一化约束的最大违反量和目标函数 `0.5 * ||x-target||²`。终点附相对基准的点距离、带符号的目标差，以及按原始系数检查的 `exactly_feasible`。负目标差可能来自未完全可行的迭代点。迭代状态 `feasibility_tolerance_met`、`kkt_tolerance_met` 采用可设容差，`budget_exhausted` 表示达到扫掠预算。 `reference_status=empty_intersection` 表示原始输入的精确交集为空，此时参考点、证书和相对误差均为 `null`。即便近矛盾约束使迭代提前达到容差，精确可行性也独立报告为假。

## 方法与结果

V0 手算例使用 `x>=0` 和 `x+y>=0`。从 `(-2,-1)` 出发，一次循环得到 `(0.5,-0.5)`。离目标最近的可行点是两条边的交点 `(0,0)`，两解相距约 0.7071。

V1 的预定判断见 [设计与验收](DESIGN.md)。在 11 个良态样例中，Dykstra 终点全部距基准不超过 1e-6。循环投影的 11 个终点均达到 1e-8 可行容差，距离基准 0.5–0.7071。五组旋转和平移保留了原始几何，正序和逆序改变访问约束的路径。这组与手算例同构的结果支持预定范围内的假设。0.1° 近并行例在 250 轮后仍耗尽预算，距解析参考点约 0.00273。两条互相冲突约束组成的例子在两种方法中都耗尽预算。[默认参数全部轨迹](evidence/benchmark.json)

Dykstra 的每个修正向量由归一化法向量与非负乘子构成。令 `q=Aᵀλ`，对应归一化浮点代理问题的对偶目标是 `λᵀ(A*target-b)-0.5*||q||²`。轨迹同时记录平稳性误差、绝对互补误差和带符号的目标差 `surrogate_objective_minus_dual`。这些是浮点诊断量，迭代点有微小违反量时，目标差可以为负。严格最优性证书只针对通过原始约束精确检查的解析点。

精确基准使用原始系数。CLI 以十进制精确解析小数，有理数运算验证目标本身、单个接触面及两个线性独立接触面的最优性。任意非空闭二维半空间交都有欧氏投影，最优法向量在活跃法向量生成的锥内，在二维可由至多两个生成元表达。若枚举耗尽，交集为空。`reference_certificate` 给出分数形式的点、目标函数和零基约束索引对应的非负乘子，可逐项复验可行、互补与平稳条件。 `reference` 是证书中点的浮点近似。完整的工作流要求输入可用于浮点迭代及输出，极端系数仍可能超出迭代的数值范围。精确枚举适合小型二维算例，每个候选最多核查全部约束。

V3 额外报告六个不同几何样例，包括带冗余约束的盒角、三角形边、用相反半空间定义的直线、单点、内部点和非平行空集。六例的参考解均匹配手算，五个非空例的 Dykstra 误差最大约 2.63e-9。测试用 `Fraction` 从导出的原始字符串独立核对所有非空基准的证书。六例不计入预定的 11 例研究结论。

## 参照与取舍

- 查阅 PyProximal 的交集投影源码及文档字符串，核对 Dykstra 的残差记忆和交集投影接口。本实验限定二维半空间，并保留逐轮数值证据。[PyProximal Intersection](https://github.com/PyLops/pyproximal/blob/main/pyproximal/projection/Intersection.py)
- 查阅 CVXPY 二次规划文档的目标与线性约束示例，用同一个 QP 形式界定实验目标。这里用二维几何建立独立基准，未运行 CVXPY 求解器。[CVXPY Quadratic Program](https://www.cvxpy.org/examples/basic/quadratic_program.html)
- 查阅 Boyd 与 Vandenberghe 的《Convex Optimization》资源入口，沿用其凸优化与对偶下界表述。[Convex Optimization](https://web.stanford.edu/~boyd/cvxbook/)

合成输入、迭代轨迹和源码均随项目保存，未引入第三方运行依赖。[独立评审与修复记录](REVIEW.md) 绑定旧版本、复现输入和当前作者复验。修订版本的独立复验待完成。
