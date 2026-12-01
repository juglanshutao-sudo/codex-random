# Blade Ledger · 基刃账本

几何代数学习者可以编辑一张运算单，逐项审计系数、交换次数、度规因子、零项与抵消。正交基中允许任意排列的 +1、−1、0 对角元。系数以任意精度有理数计算。取实 Clifford 代数的有理系数子代数。

在本目录使用 Python 3.10 或更高版本，依赖均来自标准库。

```sh
python3 -B blade_ledger.py examples/light-ray.json --trace --verify
python3 -B blade_ledger.py examples/rotor.json --json --trace --verify > rotation-report.json
python3 -B -m unittest -v
```

## 改一张运算单

`signature` 从 e1 开始列出各基向量平方。每个 `steps` 成员写入新名称，后面的操作可引用前面的结果。输入 `value` 支持标量、基刃以及有符号的项和，例如 `-2/3*e1^e4 + e2 - 1`。基刃中的下标必须严格递增。符号 `^` 在字面量中写出有向的基刃，两个一般多向量求外积使用 `wedge` 操作。两元操作为 `gp` 和 `wedge`，单元操作为 `reverse`。增删、交换操作数或修改签名再运行即可。可从标准输入传入工作表，路径写 `-`。

`--json` 输出所有步骤、来源操作数和分级展开式。加 `--trace` 保存每对有贡献或被消灭的输入项，`balances` 汇总同一目标刃上的正负有理数。`target: null` 表示该项因度规或重复外积消失。字面量可包含同类项，读入时先合并。

## 两个可重放的几何推导

- [光线与退化方向](examples/light-ray.json) 中 e1²=−1，e2²=1，e3²=0。光线 e1+e2 的平方为零，有两处不同的抵消：标量 −1 与 +1，二刃 +e1^e2 与 −e1^e2。e3 的平方直接被零度规消去。与 e3 张成的面积仍为 e1^e3+e2^e3。
- [平面旋转](examples/rotor.json) 取单位转子 R=3/5−(4/5)e1^e2。先算 R 的反转，再算 R·e1·reverse(R)。结果为 −(7/25)e1+(24/25)e2，平方仍为 1。修改有理系数可查看非单位转子产生的缩放。

## 实现与边界

产品用位集表示递增基刃。两项相乘时统计左侧下标大于右侧下标的对数，用公共下标的各个对角元缩并。外积让任何重叠下标消失。反转的交换数为 k(k−1)/2。矩阵对照器另建外代数全基：每个生成元矩阵以楔入及度规收缩构成，逐列记录行号与权重，依次作用。矩阵阶数为 2ⁿ，V1 的显式对照限为八维；稀疏计算可运行更高维。追踪行数等于各二元步骤中两侧项数的乘积。值域支持文本有理数，度规必须已在正交基中给出。

## 对照与验收

几何代数教材的位图实现及非欧氏乘法阐明了度规和重排的分工。[GA for CS 参考实现](https://geometricalgebra.org/reference_impl.html)

clifford 的 Layout 将基序与度规关联，可用于比较同一表达式在不同签名下的语义。[clifford.Layout 文档](https://clifford.readthedocs.io/en/stable/api/clifford.Layout.html)

ganja.js 将乘积及反转用于可组合运算。此处以可逐步核对的工作表实现有理转子组合。[ganja.js 作者仓库](https://github.com/enkimute/ganja.js)

以上比较基于本批立项时查阅的参考实现页面、文档和项目说明。验收涵盖欧氏旋转、不同机制产生的零、正负号、精确分数、输入诊断与矩阵对照。本项目作者 /root/p13，类别 G。本地路径 blade-ledger--a27f--p13。
