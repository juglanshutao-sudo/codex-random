# 压扁最后一点高度，什么时候才是机构？

两端 A=(−1,0)、B=(1,0) 固定，顶点 C=(0,h) 自由。只要 h 非零，两根杆乘以各自杆长后的自由相容矩阵都是 [[1,h],[−1,h]]，行列式为 2h。即使 h=10⁻¹⁷ m，零空间也只有零向量。h=0 时，C 可以作一阶竖向运动，两根杆的一阶伸长都为零。

| h (m) | 双精度 SVD 秩 | 原始十进制坐标的精确秩 | 修正后结果 |
|---:|---:|---:|---|
| 0 | 1 | 1 | `mechanism`，输出 C.y 见证 |
| 10⁻¹⁷ | 1 | 2 | `ill_conditioned`，几何零空间维数为 0，位移拒算 |

```sh
python lattice.py examples/flat_pair.json
python lattice.py examples/shallow_pair.json
```

两个运行都退出 2，诊断 JSON 写入 stderr。V3 初版给它们相同的机构判定。[修正前的非零高度](../evidence/post-v3/before-shallow.json) · [修正后的非零高度](../evidence/post-v3/after-shallow.json) · [修正后的零高度](../evidence/post-v3/after-flat.json)

双精度 SVD 先筛出数值缺秩分量。对该分量，从 JSON 原始十进制数恢复有理坐标，使用杆端坐标差构造精确矩阵。逐杆乘以正杆长保持秩和零空间。有理行消元返回真实秩和零空间基，每个基向量同时输出有理字符串 `rational_displacement`、数值展示 `displacement` 及投影残差。这样即使可辨的真机构旁边还有一个几乎零刚度的方向，机构数也仅计精确的零模态。调用 Python 函数时，直接传入的 float 输入按其实际二进制值转成有理数；CLI 会保留 JSON 输入的十进制坐标。

为控制消元开销，每个数值缺秩分量最多检查 32 个自由列、80 根杆；有理数分子/分母最多 4096 位，十进制输入系数长度或指数绝对值另限 1200。超限返回 `unresolved_rank`，组件保留 `numerical_rank`，待确认的几何秩和零空间维数均为 null。通常几何满数值秩的模型继续走双精度计算。后续平移修正将坐标差的计算提前到换算之前。仅当非零局部差本身低于浮点下界，才会返回 `coordinate_resolution`。[平移边界复核](translation.md)

复测包括两个相邻高度、平移后 1 与 1.00000000000000001 的坐标差、工作精度下重合的不同节点、同一分量中的真机构和近机构、以及消元规模超限的处置。V1、V3 两项实验 CSV 和三份正常报告逐字节一致。[19 项测试](../evidence/post-v3/tests.txt) · [五份原样本复现记录](../evidence/post-v3/replay.json)
