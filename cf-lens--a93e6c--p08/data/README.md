# 样本溯源

`example_2.nc` 与 `example_3_maskedvals.nc` 是 SciPy 1.17.0 官方发行包中的原字节，来自 `scipy/io/tests/data`。该项目依据 BSD-3-Clause 允许再分发，条款见 [SCIPY-LICENSE.txt](SCIPY-LICENSE.txt)。前者是打包温度的回归夹具，后者覆盖 NaN、精确比较等边界。两者均为权威测试样本。上游归档与案例解释见 [SciPy 数据](https://github.com/scipy/scipy/tree/v1.17.0/scipy/io/tests/data) 和 [上游测试](https://github.com/scipy/scipy/blob/v1.17.0/scipy/io/tests/test_netcdf.py)。

| 文件 | SHA-256 |
|---|---|
| example_2.nc | c32c0c0eca49d904f8df5fec254affe431ea1b7a6df554ef0c9cdf47d8de5829 |
| example_3_maskedvals.nc | 3fd37dda308980a268f5598d77b15e7894af978c94505c01cba26947831eb8c1 |

`tests/verify.py` 另行创建两时次、四站点的合成反例，用于验证负比例、端点和两种缺测码；它不代表观测数据。
