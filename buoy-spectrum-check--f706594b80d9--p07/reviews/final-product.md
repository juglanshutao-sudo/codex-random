# P07 独立产品终验

结论为**接受**。2026-12-03 UTC，由初审同一独立评审人 data_review 在 create_batch / 20261202-f706594b80d9 执行。Linux 6.18.64，Python 3.12.14。V1 记录见 [初审](product.md)。本次从统一冻结提交 `06913d1cc43da35828d44ce2e0a2ff973739f9a0` 用 `git archive 提交:项目目录` 提取临时副本，核对项目树 `85643fdc5ed156c471bc5af2e0846bf216d32240` 后运行。

### P07-1 复验

复用 V1 原始阈值样例，频带 0.0325 Hz 密度为 50，其余为零，Hm0=2、WVHT=2.02。运行 `python spectrum.py --spectra threshold-spectrum.csv --bulk threshold-met.csv --out threshold`，本版报告 1/1 within、0 exceed；V1 为 OVER_dH_m。原问题已关闭。

### V3 全局有序配对

使用缓存 NOAA 原始 NetCDF 执行 `python tools/extract2023.py --cache SOURCE_DIR --out original`。针对重建的两份 2023 CSV 和自带的两份 CSV 分别运行 `python spectrum.py --strategy ordered --spectra SPECTRA --bulk BULK --time-seconds 2400 --out OUT`。两套导出的 observations.csv、exceptions.csv、summary.json、energy.svg 逐字节一致，也与既有交付物一致。重开逐行数据，12 条频谱分配给 12 条不同标准观测，每条 uses_of_bulk=1，签名时差全部为 +2400 秒；站级报告的总绝对时差为 28,800 秒、multiple_optimal_pair_sets=false。已记录最优解所用的时间，未用残差挑选组合。

运行 `python tools/compare_strategies.py`。同站同窗口的旧最近邻选中 11 条不同标准记录并产生 10 个超差；有序配对超差 0，Hm0 平均绝对差 0.002336677378321328 m。缩至 1200 秒时两者均只匹配 10 条且均超差。2005 年严格同时配对为 45 条、43 条阈内、2 条超差。15 项测试通过，含两侧 6 个时刻子集的穷举与平局判断。

**终验接受。** 两份档案和时间容差边缘行为均可复现；配对仍取决于各站的实际采样窗口。[NDBC 原始频谱文件](https://dods.ndbc.noaa.gov/thredds/fileServer/data/swden/46042/46042w2023.nc)
