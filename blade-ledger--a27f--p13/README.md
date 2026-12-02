# Blade Ledger · 基刃账本

几何代数学习者可以编辑一张运算单，逐项审计系数、交换次数、度规因子、零项与抵消。正交基中允许任意排列的 +1、−1、0 对角元。系数在分数域中精确计算，给出对应实 Clifford 代数中的有理系数结果。

在本目录使用 Python 3.10 或更高版本，依赖均来自标准库。

```sh
python3 -B blade_ledger.py examples/light-ray.json --trace --verify
python3 -B blade_ledger.py examples/rotor.json --json --trace --verify > rotation-report.json
python3 -B -m unittest -v
```

## 改一张运算单

`signature` 从 e1 开始列出各基向量平方。每个 `steps` 成员写入新名称，后面的操作可引用前面的结果。输入 `value` 支持标量、基刃以及有符号的项和，例如 `-2/3*e1^e4 + e2 - 1`。基刃中的下标必须严格递增。符号 `^` 在字面量中写出有向的基刃，两个一般多向量求外积使用 `wedge` 操作。两元操作为 `gp` 和 `wedge`，单元操作为 `reverse`。增删、交换操作数或修改签名再运行即可。可从标准输入传入工作表，路径写 `-`。

`--json` 输出所有步骤、来源操作数和分级展开式。加 `--trace` 保存每对有贡献或被消灭的输入项，`balances` 汇总同一目标刃上的正负有理数。`target: null` 表示该项因度规或重复外积消失。字面量可包含同类项，追踪模式的 `input_terms` 保存每项原文、起始列（从 1 计数）和有符号贡献，合并前后的值均可核对。JSON 中重复字段会被指出。

## 三个可重放的几何推导

- [光线与退化方向](examples/light-ray.json) 中 e1²=−1，e2²=1，e3²=0。光线 e1+e2 的平方为零，有两处不同的抵消：标量 −1 与 +1，二刃 +e1^e2 与 −e1^e2。e3 的平方直接被零度规消去。与 e3 张成的面积仍为 e1^e3+e2^e3。
- [平面旋转](examples/rotor.json) 取单位转子 R=3/5−(4/5)e1^e2。先算 R 的反转，再算 R·e1·reverse(R)。结果为 −(7/25)e1+(24/25)e2，平方仍为 1。修改有理系数可查看非单位转子产生的缩放。

- [平面射影交点](examples/intersection.json) 在 (1,1,0) 中以向量 a·e1+b·e2+c·e3 表示直线 ax+by+c=0。直线 x=2 与 y=3 的外积是 P=e1^e2−3e1^e3+2e2^e3。它满足直线 x+y−5=0 的关联检验 L∧P=0，将常数改为 −4 即得非零三刃。平行直线 x=2、x=4 的交点只有 e1^e3 分量，齐次权重为零。[真实 CLI 记录](evidence/intersection.txt)

## 实现与边界

产品用位集表示递增基刃。两项相乘时统计左侧下标大于右侧下标的对数，用公共下标的各个对角元缩并。外积让任何重叠下标消失。反转的交换数为 k(k−1)/2。矩阵对照器以外代数递增下标元组为列标，按楔入及度规收缩确定列中唯一可能的非零行，依次施加各生成元。每个生成元矩阵的阶数为 2ⁿ，计算只构造真正访问的列。512 维样例只访问 6 个生成元列。稠密工作表仍可能产生 2ⁿ 个输出基刃，每个两元步骤的追踪行数等于两侧项数的乘积。所有输出在内存中构造。输入签名必须显式列出对角元，非对角 Gram 矩阵需先换基。字面量支持有符号整数和正整数分母，能处理的整数规模还取决于 Python 的整数/十进制串转换限制与可用内存。

## 对照与验收

几何代数教材的位图实现及非欧氏乘法阐明了度规和重排的分工。[GA for CS 参考实现](https://geometricalgebra.org/reference_impl.html)

clifford 的 Layout 将基序与度规关联，可用于比较同一表达式在不同签名下的语义。[clifford.Layout 文档](https://clifford.readthedocs.io/en/stable/api/clifford.Layout.html)

ganja.js 将乘积及反转用于可组合运算。此处以可逐步核对的工作表实现有理转子组合。[ganja.js 作者仓库](https://github.com/enkimute/ganja.js)

以上比较基于本批立项时查阅的参考实现页面、文档和项目说明。验收涵盖欧氏旋转、不同机制产生的零、正负号、精确分数、输入诊断与矩阵对照。本项目作者 /root/p13，类别 G。本地路径 blade-ledger--a27f--p13。

## 复验与证据

```sh
python3 -B evidence/spike.py
python3 -B evidence/compare.py
python3 -B evidence/sparse_dimension.py
# 可选外部参照，另需 SymPy（实测 1.14.0）
python3 -B evidence/quaternions.py
```

遍历 0 到 3 维所有签名及四种四维签名，逐对比较两种实现，再验证结合律、反转反同态与混合级有理输入。外部 SymPy 哈密顿四元数积独立覆盖 Cl(0,2) 的 192 组有理样本。三种几何示例中每一步均可修改重算。[逐阶段记录](docs/stages.md) · [独立评审](docs/review.md) · [样例 JSON 导出](evidence/rotation-report.json)
