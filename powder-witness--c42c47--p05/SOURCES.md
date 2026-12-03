# 输入数据与再使用

**方解石原始扫描。** Adriana Jiménez-Vázquez, *X-ray diffraction patterns of mineral phases: amethyst (quartz), graphite, and calcite*, Zenodo (2026), Universidad Juárez Autónoma de Tabasco。原始 `examples/Calcite.dat` 保留所下载字节，MD5 为 `40df5bee29bb6a2278459753a531b4dc`，与发布记录一致。Bruker D8 Advance，Cu Kα，10–90°，0.04° 步长，每步 0.5 s，共 2,001 点。Zenodo API 的许可字段为 cc-by-4.0。衍生的峰表、分析 CSV 与图由本项目制作；图上强度按各轨最大值归一化。[数据记录](https://doi.org/10.5281/zenodo.20032690) · [记录 API](https://zenodo.org/api/records/20032690) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

`examples/pick.py` 用 SciPy 1.17.0 的 find_peaks，在原始计数上取 prominence ≥45、最小间隔 6 个采样点，再保留 15–70° 的峰。重建方法为 `python examples/pick.py`，标准输出可与随包 CSV 比对。拾取脚本需要额外安装 scipy==1.17.0，运行对峰台本身仅需 requirements.txt。原作者未报告 Kα1 分离和仪器零偏。

**原始晶体结构。** 下列 CIF 取自 Avogadro 中的 Crystallography Open Database 镜像，原文件注明数据属于公有领域，保留文件头及原作者。前两份由 AMCSD 提供原始记录。下载与核对日期为 2026-12-02，镜像树版本 e1146f240b6d9fe5e2ffe267f334610dfe4467e1。

| 结构 | 原始来源 | 文件 |
|---|---|---|
| 方解石 COD 9009668 | H. Sitepu, B. H. O'Connor, D. Li (2005), J. Appl. Cryst. 38, 158–167；合成方解石，GSH 模型 | [原 CIF](https://github.com/cryos/avogadro/blob/e1146f240b6d9fe5e2ffe267f334610dfe4467e1/crystals/carbonates/CaCO3-Calcite.cif) |
| 白云石 COD 9001004 | R. J. Reeder & S. A. Markgraf (1986), American Mineralogist 71, 795–804；24°C 精修 | [原 CIF](https://github.com/cryos/avogadro/blob/e1146f240b6d9fe5e2ffe267f334610dfe4467e1/crystals/carbonates/CaMgC2O6-Dolomite.cif) |
| α 石英 COD 5000035 | G. Will, M. Bellotto, W. Parrish & M. Hart (1988), J. Appl. Cryst. 21, 182–191 | [原 CIF](https://github.com/cryos/avogadro/blob/e1146f240b6d9fe5e2ffe267f334610dfe4467e1/crystals/oxides/SiO2-Quartz-alpha.cif) |
| 硅 COD 9008566 | R. W. G. Wyckoff (1963), Crystal Structures, vol. 1, 7–83；记录注明 1573 K，存于 evidence/ 作设置与温度对照 | [原 CIF](https://github.com/cryos/avogadro/blob/e1146f240b6d9fe5e2ffe267f334610dfe4467e1/crystals/elements/Si-Silicon.cif) |

**室温硅标样。** NBS Monograph 25, Section 13，印刷页 35（PDF 第 41 页）。Silicon 表在 Cu Kα1、λ = 1.540598 Å、25 ± 1°C 条件下并列列出 d (Å)、I、hkl 与 2θ (°)。本包独立录入前六条峰的实验数值，并以表列 a = 5.43088 Å 和标准金刚石结构写成简化模型 silicon-25C.cif。政府技术出版物数值由原始公开表取得，未随包拷贝页面、商业卡片或他人图片。[原始表](https://nvlpubs.nist.gov/nistpubs/Legacy/MONO/nbsmonograph25-13.pdf#page=41) · [NIST 出版物授权说明](https://www.nist.gov/open/copyright-fair-use-and-licensing-statements-srd-data-software-and-technical-series-publications)

程序自绘叠图；没有打包第三方软件二进制文件。Gemmi 0.7.3、NumPy 2.3.5 和 Matplotlib 3.10.8 通过 requirements.txt 安装，保留各软件自身许可。
