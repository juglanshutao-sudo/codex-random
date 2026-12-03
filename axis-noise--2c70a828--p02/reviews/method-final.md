# P02 · V3 独立方法终验

评审者 method，批次 20261202-2c70a828，Dot 未介入。冻结提交 `a685db32b57cef9dcde4d380919c4e6f38989e96`。从 `/tmp/umber-extract.py` 提取 67 个跟踪文件。CPython 3.12.14、NumPy 2.3.5、Linux x86_64；工作目录 `/tmp/umber-p02-method-v3`。

**通过本项目声明范围内的方法终验。** 将 V1 报告留存的 `zero.json`、`isotropic.json` 分别送入 `python3 axis_noise.py study --design FILE --out OUT`。两个命令均返回 0，各自保存三次试验。前者的总体状态依序为 [finite, vertical, finite, finite]，后者为 [finite, isotropic, finite]。退化斜率留空，两份全量汇总中各个方法的 MAE 均等于从压缩试验行独立计算的绝对误差均值。竖直与等向总体目标均不再造成整包丢失。

`python3 -m unittest discover -s tests -q` 输出 `Ran 10 tests ... OK`。默认 `study` 的五项成果和冻结的 `evidence/registered` 逐字节相同。以 `evidence/v3/seed8.json`、`weak-signal.json` 重新生成试验包并通过 `risk` 导出，两份 CSV 与冻结的诊断表逐字节相同。种子 8 小样本正斜率组真比赢 219/240，平均绝对误差仍比 OLS 多约 0.94150。分别从 `replay` 还原试验 82、207 的 24 对观测，按误差标准差白化并用 NumPy 的 SVD 作主轴回归，独立斜率为 −334.7322964238343、1402.6038027142679。完整分母和按最大误差删除一次的敏感性数字分别列出，有助区分单次翻转和通常胜率。

结论适用于给定的线性、同方差、独立模拟误差与所列种子。种子 8 是针对失败挑出的见证，不能据此估算跨种子的失败频率。实际设备上的误差比须由外部校准或重复测量提供。复跑产物为上述工作目录的 `zero`、`iso`、`seed8`、`weak`。
