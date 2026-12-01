# 研发记录

以下运行均在本批次 2026-12-01 UTC 的 Linux 工作区（Python 3.12.14）。存档的图像作者已打开检查。原始网格与源全部在本项目内生成。

| 阶段 | 要解决的问题 | 实际变化 | 证据与当时剩余事项 |
|---|---|---|---|
| V0 | 骑士步跨两格，在矩形边缘与多源情形是否仍能用八分区公式计算 | 开发整数多源最短路，独立构造八分区公式；双源 12×7 核心演示 | 运行 `python v0.py`，四个掩模 336 个点评分，路径不一致数为零。[原始输出](evidence/v0.txt)。尚待全图、理论证据和用户入口 |
| V1 | 量化误差与最近源决策的差别，按冻结方案再现失败方向 | 提供自定义矩形与多源 CLI，生成完整实验、逐像素精确平方距离、归属分类、精确分数认证、两种尺度、图和报告 | `python compass.py study --out evidence/study` 产生 48 组，351,280 条。[终端报告](evidence/report.txt)及[测试](evidence/tests.txt)。预定的合并假设在指定图形上获得支持；33² 单图的归属不稳定数未减半。独立审查与随后深化另记 |

## 复现和数据版本

```sh
python compass.py study --out my-run
python report.py my-run
sha256sum my-run/*
python -m unittest -v
```

CPython 3.12.14 下本次结果的 SHA-256 如下。不同 Python、zlib 版本可能生成不同的压缩字节；此时解压逐行比较即可。表格算法不依赖线程、时钟或随机种子。

| 文件 | SHA-256 |
|---|---|
| `directions.csv` | `1fdaef8bcd8d09bbdeb61142066cbafe5f48043b7c9050b183acf42b1272ff0e` |
| `pixels.csv.gz` | `7c63a71c7275e5e6d2cc5313536f12ff86ffc522d4fe1413e1def44ac3231494` |
| `scenes.json` | `247d43b07f0421acc4d4dc9f64690af18fcf293b42d952bd81319b0010244019` |
| `summary.json` | `989f47c719980f39f4b7fd310f921426865ae63128a0adc810644cb388340d89` |

冻结协议 SHA-256 为 `5d6fd41e2b7bdcc3f22ddac8c9cf7bdce7956b2992ae2419c3e57ce5d391a1b6`；归属加项为 `1c63fa4844a1959cdfcd9d2ffcc00334300507df084c2c88f1e2564e8b4e24d5`。文献实际阅读日期为 2026-12-01，比较点及取舍见两份协议和数学推导。
