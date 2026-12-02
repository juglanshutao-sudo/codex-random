# CIE 开放数据

原始数据均由 International Commission on Illumination (CIE), Vienna, AT 发布，本地 CSV 字节与其元数据列出的 SHA-256 一致。下列各数据集均采用 [CC BY-SA 4.0 International](https://creativecommons.org/licenses/by-sa/4.0/) 许可。

| 数据集 | 出版年 | 数据与 DOI |
|---|---|---|
| Colour-matching functions of CIE 1931 standard colorimetric observer | 2019 | [原 CSV](https://files.cie.co.at/Publications-datasets/CIE_xyz_1931_2deg.csv) · [10.25039/CIE.DS.xvudnb9b](https://doi.org/10.25039/CIE.DS.xvudnb9b) |
| CIE standard illuminant D65 | 2019 | [原 CSV](https://files.cie.co.at/Publications-datasets/CIE_std_illum_D65.csv) · [10.25039/CIE.DS.hjfjmt59](https://doi.org/10.25039/CIE.DS.hjfjmt59) |
| CIE standard illuminant A - 1 nm | 2018 | [原 CSV](https://files.cie.co.at/Publications-datasets/CIE_std_illum_A_1nm.csv) · [10.25039/CIE.DS.8jsxjrsn](https://doi.org/10.25039/CIE.DS.8jsxjrsn) |

同目录保留各出版方元数据 JSON。应用在共同的 360–830 nm 上按波长连接原始表格，保留 1 nm 间距；导出结果增加混合光源、合成样片反射率及参考光与观测光下的逐纳米三刺激差贡献列。含 CIE 表的导出 CSV 采用同一许可，并将署名与许可放在首条数据行的 source_license 列。独立校验器读取元数据，逐个核对原表的 SHA-256 与许可。
