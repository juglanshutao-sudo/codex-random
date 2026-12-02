# P14 冻结 V3 独立复验

任务 `/root/review_systems`，未参加实现。commit `e8d36f2f9b4fbc3c60b1bff8b1b6a3de65f9abb7`，项目 tree `d7fd893870bae402a2f3e49d82c8450afecc2728`。Linux / CPython 3.12.14 / NumPy 2.3.5；在版本表指向的冻结目录运行，脚本路径指本评审目录。

**通过。** 对 V1 的三项意见均以原输入复验。混合 [1,true] 与重复输入名各退出 2，错误指出 x。带 CLI 方向的报告返回有效方向和补零的孤立输入。原三维广播和共享平方图仍得投影 37.5，中心差分 37.50000000071195。另对方向中的重复键和 seed 的嵌套布尔值，CLI 也分别报告字段并退出 2。

新图取 x=(−.1,.9) 的列向量、b=(.3,−.7) 的行向量、s=1.5 及无关输入 w，输出 yᵢⱼ=s·sin²(xᵢ+bⱼ)。逐坐标用解析公式核对全部四行六列；两种涉及 x、b 的偏导为 s·sin(2z)，对 s 为 sin²(z)，跨行列和孤立输入为零。反向矩阵最大绝对误差 1.11e−16，中心差分相对同一解析式的最大绝对误差 4.00e−10。用报告的 seed、含补零的 direction、步长及原图另启进程，包含 Jacobian 的整份回放逐项相等。

实际执行 `OPENBLAS_NUM_THREADS=1 python -B` 加本目录的 inspect.py、final_check.py，以及产品的 verify.py。后者十组通过，含故意错误的加法反向规则，一次方向投影通过而 Jacobian 标出两个错误坐标。矩阵核验限于所给输入、算子、坐标上限及差分精度。

[V1 反例重跑](final-original.txt) · [独立新图与公式](final_check.py) · [观察输出](final-observed.txt)
