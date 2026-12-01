# Delta 100 六分钟实测阶梯

摄影师 Rafał Łukawiecki 在个人感光测定项目中公开了 Delta 100 黑白负片、DD-X 1+4 的密度计读数。这里取 `delta100.ddx1.4.csv` 中全部 21 行的 `He` 与 `6 min` 两列，将列改名为 `logH`、`density`，加了从 1 起算的阶梯编号，统一部分小数的书写。未选带有额外曝光的 `6 min 3e` 列。[原 CSV](https://raw.githubusercontent.com/RafalLukawiecki/film_tests/master/delta100.ddx1.4.csv) · [实验环境与数据使用说明](https://github.com/RafalLukawiecki/film_tests#how-to-use-for-film-testing)

上游将 He 解释为相对对数曝光。其示例将曝光计指定为 Eseco SL-2，6 分钟为显影时间。此文件没有单列未曝光片基读数。随附账本采用该列的最低记录值 0.10 作为底灰估计，与上游描述的处理方式一致。独立测得的底灰可能改变给定净密度对应的 logH。

取材核对日期为 2026-12-01。上游仓库按 GPL-2.0 分发，提取和改列的样本以同一许可证提供，原作者为 Rafał Łukawiecki。示例账本嵌入了该样本，分发样例时附带此来源说明和许可证。[GPL-2.0 全文](COPYING) · [上游许可证](https://github.com/RafalLukawiecki/film_tests/blob/master/LICENSE)

## 配对样本的坐标来历

`paired/film.csv` 逐阶保留同一列实测密度。`paired/reference.csv` 用 Dw = 3 − He 重算，按相反行序保存，以验证按名称匹配。这里的 3 是任意相对零点的入射 logH₀。它不是有校准证书或独立测量的硬件参考片。两表与示例账本采用上面的样本许可。实际实验可直接使用自己的同名阶梯校准读数。
