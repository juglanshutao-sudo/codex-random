# 工作流依据与样本来源

以下文档于 2026-12-03 查阅。随附程序以独立实现处理 CSV，原始数据保持各自出处。

| 参照与实际观察 | 在本项目中的对应能力 | 能力边界 |
|---|---|---|
| PmagPy 均值教程从 MagIC 贡献 19938 导出 Northern Cady Mountains 研究的 48 条站表记录。教程说明 `dir_tilt_correction=0/100` 区分地理与地层坐标，演示先拆分极性，再报告 D、I、n、R、k、α95。 | 单次运行始终分别汇总地理、地层方向，保留 n 和 R，支持跨北均值。 | 这里按站汇总样本；教程演示的是不同层级的站方向合成。不做极性自动拆分、k 或 α95。 [教程](https://pmagpy.github.io/PmagPy-docs/example_notebooks/template_notebooks/mean_determination.html) · [原研究](https://doi.org/10.1029/JB095iB04p04597) |
| 《Essentials of Paleomagnetism》附录 B.1.3、图 B.4 以倾向 40°、倾角 20°、走向 310° 说明绕走向退倾，规定向下的磁方向用下半球表示。 | V0 用这组几何条件核对沿走向向量不动和顺层向量变水平，再用 80 条上游算例判断旋转符号。 | 教科书还教授等面积网上的人工构图，本工具输出数值。 [附录](https://pmagpy.github.io/Essentials-JupyterBook/appendix-b/) |
| PmagPy 的 MagIC 文档列出 `bedding_dip_direction` 与 `bedding_dip`；其 `azdip_magic` 段定义 AZDIP 中的 Strike/Dip 为向走向右侧下倾，还单独记录钻芯的 Azimuth/Plunge。 | 层面输入明确要求倾向，与样本磁方向分表，走向字段误传会在表头校验时阻止计算。 | 适配器只转换随附样表。其他 MagIC 表需先选分量、坐标、站点与定向质量再导出 CSV。 [MagIC 工作流](https://pmagpy.github.io/PmagPy-docs/documentation_notebooks/PmagPy_MagIC.html) |

## 两组可离线核验的公开输入

**旋转校准。** 上游 PmagPy 提交 `c34867a62027d29572ac9e453a71951978b6bb38` 的 `data_files/di_tilt` 含 80 行四列输入和 80 行参考解，配套程序说明字段为 D、I、倾向、倾角，输出方向保留一位小数。原文件完整随附。第 1–40 行与第 41–80 行分属两种层面。原件未提供实测地点、站号或样本号，`BED-*` 和 `row-*` 是由本项目生成的复算标签。同一产状可出现在许多地质站，通用 CLI 始终要求显式站号。[固定版数据](https://github.com/PmagPy/PmagPy/tree/c34867a62027d29572ac9e453a71951978b6bb38/data_files/di_tilt) · [上游程序](https://github.com/PmagPy/PmagPy/blob/c34867a62027d29572ac9e453a71951978b6bb38/programs/di_tilt.py)

**具名样本与站均值。** 同一提交的 `data_files/dmag_magic` 教学用目录含研究 DOI 10.1002/GGGE.20174 的贡献记录，站表中列出 Jan Mayen 的真实站号。筛选 `location=Jan Mayen`、地理坐标 0、方法代码含独立标记 `DE-FM`、描述为 `Site direction included in results table`，保留全部六站并排除 VGP 重复行。随附这六站的完整样本行、六条站均值行、站表成员中 A 分量/地理坐标 0/质量 g 的全部 42 条标本行，以及原始行号对照。适配器选 `result_quality=g`、分量 A、地理坐标 0 的 42 行；每站提取明示的 `bed_dip_direction/bed_dip`（均为 0/0），随后用 `sample` 和 `site` 串联输出。固定样表可能经过教学整理，复核对象为所引版本。[上游样表](https://github.com/PmagPy/PmagPy/tree/c34867a62027d29572ac9e453a71951978b6bb38/data_files/dmag_magic) · [研究](https://doi.org/10.1002/ggge.20174) · [原始行号](data/jan_mayen/raw/source_rows.csv)

**归属。** PmagPy 仓库的 BSD 三条款许可随项目保留，原数据贡献和引用见贡献记录。文档中对三种参照的说明均为本项目分析。[许可](data/PMAGPY-LICENSE.txt) · [贡献记录](data/jan_mayen/raw/contribution.txt)

| 上游文件 | 原件 SHA-256 |
|---|---|
| `di_tilt/di_tilt_example.dat` | `865f98cae5f197fec3c177759e404c3fce1c863902b4ea626f3c4b33b25ada8f` |
| `di_tilt/di_tilt.out` | `253a2b1d7748817646413508d549eca61c188a3922753a908595b1c4cb341f0a` |
| `dmag_magic/samples.txt`（完整上游文件） | `e9afd65ae043570fd481b478ae845f38206ed1872e89b37f87f2aea86b88ab63` |
| `dmag_magic/sites.txt`（完整上游文件） | `649e72bd54e79d342615fb484c208d42550b9e6263105f5b4efe55a53fb6c74e` |
| `dmag_magic/contribution.txt` | `d6f6b47aaf22ed505020fa3d8f5075cf761aca17c36fa22a32b004673c1680c3` |
| `dmag_magic/specimens.txt`（完整上游文件） | `1cbfcb515faf174de3b0cff37098899d2025dbd6180d5dd8ffd9a1c2304d3c23` |
