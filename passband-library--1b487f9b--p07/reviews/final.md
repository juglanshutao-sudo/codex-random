# P07 V3 独立终验

**结论：V1 的两项端点问题已关闭，新增真实传感器响应流程通过本轮独立复算。** 终验者为 P09 负责人，未参与 P07 开发。冻结版本为 `68f1330fbf4bca44b83967572bdfdc9a350f0957`，31 份登记文件逐一重算 Git blob 标识，与该提交一致。复算在另建的临时目录内执行，环境为 Python 3.12、NumPy 2.3.5 和 Spectral Python 0.26。

## 原缺陷与窄带反例

从零写入 ENVI 类型 5、小端单行谱以及目标 CSV，通过 `python -B passband.py edge.hdr edge.csv` 读取。可用源读数均设为 0.73。每一案例分别用 nm 和等价 µm 表达，所有输出字段相等。

| 源中心 / nm | 各源宽 | 目标中心 / 宽 | 返回状态和值 | 有效长度覆盖 |
|---|---:|---|---|---:|
| 400 | 1.2 | 401.2 / 1.2 | no_overlap，null | 0 |
| 400、401.3 | 1.3 | 400.65 / 2.6 | full，0.73 | 1 |
| 400 | 1.2 | 401.199999999999 / 1.2 | partial，0.73 | 8.333333333333333e−13 |
| 400、401.300000000001 | 1.3 | 400.65 / 2.6 | partial，0.73 | 0.9999999999996154 |

第一例没有虚假来源项，第二例响应覆盖亦为 1。后两例分别保留 1e−12 nm 的真实交叠与空隙。独立复验脚本为 `/tmp/p09work/p07final/final.py`，命令为 `/tmp/lab41-oracles/bin/python final.py`。另在产品副本 `repo/` 执行 `python -B -m unittest discover -s tests -v`，10 项均通过。

## 原始响应交叉检验

以冻结版本的 `examples/import_relab.py measurement.tab relab` 写出真实源库，分别用 `examples/import_oli.py L8_OLI.txt` 和同命令加 `--gaussian` 生成两种目标表。实执 `passband.py relab/relab.hdr --source-bands relab/assumed-widths.csv --response-curves oli.csv` 和对应高斯 CLI。从原始 RELAB 表独立拆出 226 对读数，经 SPy 打开转换后的 ENVI 库，波长和读数逐项相等。RELAB 原表 SHA-256 为 `23801ddeea1ce48fe72e8fda48cb13dc79ccc384f7d0a2ff8c18f14e242ac326`，OLI 原表为 `b72820699895966a13b0e7b07bf8d58a0e5a4672c3de6503371213f991380233`。 [USGS/NASA 仪器数据的 ACOLITE 固定版本表](https://raw.githubusercontent.com/acolite/acolite/a030bc464488d19fda8aa07161db923321fbe156/data/RSR/L8_OLI.txt) · [PDS RELAB 源数据](https://pds-geosciences.wustl.edu/speclib/urn-nasa-pds-relab/data_reflectance/bdr2/c01ag0.tab)

审查者另从原始 OLI 文本按波段号拆表，用每个响应节点和源带边界划分小段。对线性响应而言，小段中点响应乘宽度给出该段面积。以这些面积直接对源读数加权，独立于产品的有理数原函数和作者的 SciPy 程序。同时从原表重新插值两个半峰交点，按中心、FWHM 构建 SPy BandResampler。

| 波段 | 节点 | 工具曲线结果 | 独立分段中点 | 工具高斯与 SPy | 曲线减高斯 |
|---|---:|---:|---:|---:|---:|
| OLI-1 | 33 | 0.8925667705220499 | 0.8925667705220500 | 0.8924780138336492 | 0.0000887566884 |
| OLI-8 | 205 | 0.9000249392029201 | 0.9000249392029200 | 0.8999609434961426 | 0.0000639957068 |

各带返回 full，贡献之和与独立积分相符。再将两条原始响应的所有振幅各乘 7，两个归一结果均逐值不变。原始样本归属的元数据分歧和源带统一 10 nm 的情景假设仍限制物理解释。本次检验覆盖公开表的均值响应，未检验真实仪器校准、厂商软件或原始响应标准差的传播。
