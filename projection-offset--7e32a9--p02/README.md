# Projection Offset

给定起点和一组二维线性不等式，比较“找到可行点”与“找到最近可行点”的差距。两个迭代方法使用相同的输入和约束顺序，另以解析活跃集枚举作为独立基准。主要难点是区分可行与最优，并如实呈现近并行边界的预算耗尽。

## 运行

Python 3.10 或更新版本，只使用标准库。在项目目录执行下列命令。

```bash
python projection.py solve example.json > solve.json
python projection.py benchmark > benchmark.json
PYTHONDONTWRITEBYTECODE=1 python -m unittest -v
cmp benchmark.json evidence/benchmark.json
```

每条约束 `[a,b,c]` 表示 `a*x+b*y<=c`。输入也支持标准输入，执行 `python projection.py solve - < example.json`。可以指定 `--sweeps` 和 `--tolerance`。自定义预算输出 `nonregistered_parameters` 以保留实验预定参数的含义。

JSON 提供归一化后的约束、起点、解析基准与两组完整轨迹。每轮记录点、最大约束违反量和目标函数 `0.5 * ||x-target||²`。终点附相对基准的点距离和带符号的目标差。负目标差可能来自未完全可行的迭代点。若基准未找到可行候选，`reference` 为 `null`。终止状态 `budget_exhausted` 表示达到扫掠预算。

## 方法与结果

V0 手算例使用 `x>=0` 和 `x+y>=0`。从 `(-2,-1)` 出发，一次循环得到 `(0.5,-0.5)`。离目标最近的可行点是两条边的交点 `(0,0)`，两解相距约 0.7071。

V1 的预定判断见 [设计与验收](DESIGN.md)。在 11 个良态样例中，Dykstra 终点全部距基准不超过 1e-6。循环投影的 11 个终点均可行，距离基准 0.5–0.7071。五组旋转和平移保留了原始几何，正序和逆序改变访问约束的路径。这组与手算例同构的结果支持预定范围内的假设。0.1° 近并行例在 250 轮后仍耗尽预算，距解析参考点约 0.00273。两条互相冲突约束组成的例子在两种方法中都耗尽预算。[默认参数全部轨迹](evidence/benchmark.json)

Dykstra 的每个修正向量由归一化法向量与非负乘子构成。令 `q=Aᵀλ`，对偶下界是 `λᵀ(A*target-b)-0.5*||q||²`。实现同时记录平稳性误差、绝对互补误差和当前目标值与对偶下界的绝对差。迭代点可能仍有微小违反量，此时绝对差仅作数值残差。最近点基准枚举目标本身、每条边的垂足和每两条非平行边的交点，再筛选可行候选。这覆盖二维可行多面体投影的活跃集类型。实现采用双精度，参考筛选容差为 1e-10。极端尺度、接近不可行的输入和近奇异交点可能受舍入误差影响。解析枚举适合小型二维算例，每个候选需逐条核查约束。

## 参照与取舍

- 查阅 PyProximal 的交集投影源码及文档字符串，核对 Dykstra 的残差记忆和交集投影接口。本实验限定二维半空间，并保留逐轮数值证据。[PyProximal Intersection](https://github.com/PyLops/pyproximal/blob/main/pyproximal/projection/Intersection.py)
- 查阅 CVXPY 二次规划文档的目标与线性约束示例，用同一个 QP 形式界定实验目标。这里用二维几何建立独立基准，未运行 CVXPY 求解器。[CVXPY Quadratic Program](https://www.cvxpy.org/examples/basic/quadratic_program.html)
- 查阅 Boyd 与 Vandenberghe 的《Convex Optimization》资源入口，沿用其凸优化与对偶下界表述。[Convex Optimization](https://web.stanford.edu/~boyd/cvxbook/)

合成输入、迭代轨迹和源码均随项目保存，未引入第三方运行依赖。V0 和 V1 的证据由作者执行，独立评审和后续迭代待完成。
