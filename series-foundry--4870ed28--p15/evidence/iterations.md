# 迭代记录

## V0 · 单个手算递推

[evidence/v0.py](v0.py) 从 g=x+g² 得到前八个正次数系数。运行 `python3 evidence/v0.py` 可重现 [原始输出](v0.txt)。此版本只接收固定二次函数，没有有理数通用输入、未知尾项或可重放证书。

## V1 · 商环与双向回代

使用稠密有理数系数、显式精度和逐阶三角方程，覆盖加减乘、两种求逆及复合。项目内三份参照决定单位和复合逆的边界、SageMath 对照实例和 Catalan 闭式校验。测试包含 55 个种子固定的有理数随机回代及投影、逐字段篡改、非法常数与不同精度传播。运行 `python3 -B -m unittest discover -s tests -v` 可重现 [V1 检查](v1-tests.txt)。[双向回代证书](catalan-certificate.json) 可通过 `python3 series.py verify examples/catalan.json evidence/catalan-certificate.json` 重放。
