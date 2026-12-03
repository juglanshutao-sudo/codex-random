# 迭代记录

## V0 · 单个手算递推

[evidence/v0.py](v0.py) 从 g=x+g² 得到前八个正次数系数。运行 `python3 evidence/v0.py` 可重现 [原始输出](v0.txt)。此版本只接收固定二次函数，没有有理数通用输入、未知尾项或可重放证书。

## V1 · 商环与双向回代

使用稠密有理数系数、显式精度和逐阶三角方程，覆盖加减乘、两种求逆及复合。项目内三份参照决定单位和复合逆的边界、SageMath 对照实例和 Catalan 闭式校验。测试包含 55 个种子固定的有理数随机回代及投影、逐字段篡改、非法常数与不同精度传播。运行 `python3 -B -m unittest discover -s tests -v` 可重现 [V1 检查](v1-tests.txt)。[双向回代证书](catalan-certificate.json) 可通过 `python3 series.py verify examples/catalan.json evidence/catalan-certificate.json` 重放。

## V2 · 证书解析与乘法逆复验

[独立系统审查](../../_lab/batches/20261202-4870ed28/reviews/systems/P15/review.md) 在 V1 用重复键穿过首阶证书检查，并发现 verify 拒收合法乘法逆。复现后的[失败记录](v2-before.txt)与[修复后记录](v2-tests.txt)保留于此。输入、证书任意层的重复字段均以退出码 2 拒绝。乘法逆验证按原始输入和候选的 Cauchy 对角线逐阶核对声明的乘积，并核对单位元。合法降精度、篡改证书和伪造恰好吻合错误候选的乘积都加入了回归测试。[V2 代码指纹](v2-sha256.txt)和[可重算的乘积证书](unit-certificate.json)记录此阶段。

## V3 · 第一项不确定系数的两个取值

V1 的输出能给精度数字。V3 对六种运算逐个构造两套与原始有限数据相符的输入，在每个输入原先的首个未知次数上选择 0 或 1，然后实际运算到比保证精度高一阶。验证器从项目案例重算共同前缀，逐个核对延拓保留旧系数并精确多给一阶，再检查下一个系数的两种取值不同。可分别运行 `python3 boundary.py examples/precision.json` 和 `python3 boundary.py examples/joint-tail.json` 观察单方、双方面的未知尾项如何进入复合。[完整见证](precision-witness.json) · [命令行复算记录](v3-demo.txt) · [回归结果](v3-tests.txt)

交叉检查包含 218 个带不同精度和消失次数的案例，逐个重算两个输出。额外构造仅同时改变两端才能出现分歧的乘积与复合。篡改首个未知阶、已知系数、输出前缀、延拓精度或首次分歧均应被拒收。V2 的核心代码和测试校验和在 V3 仍可直接重放。
