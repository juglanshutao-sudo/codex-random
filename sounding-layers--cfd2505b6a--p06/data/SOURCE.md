# 原始资料与发布范围

Durre, Imke, Xungang Yin, Russell S. Vose, Scott Applequist, Jeff Arnfield, Bryant Korzeniewski, Bruce Hundermark (2016). Integrated Global Radiosonde Archive (IGRA), Version 2, v2.2. NOAA National Centers for Environmental Information. 本次摘录为美国 Fairbanks（USM00070261），2000-01-01 名义 00、12 UTC 的两次完整观测，访问日期 2026-12-02。头中压力和非压力层数据源均为 ncdc6301（美国 Rawindsonde 档案）。[数据 DOI](https://doi.org/10.7289/V5X63K0Q) · [引用与数据使用条款](https://www.ncei.noaa.gov/metadata/geoportal/rest/metadata/item/gov.noaa.ncdc:C00975/html) · [IGRA 数据政策](https://cds.climate.copernicus.eu/licences/igra-data-policy)

这些数值来自公开的美国站气象观测。按 IGRA 公开交换政策随项目附上原始观测、来源及引用；NOAA/NCEI 不保证观测精度或完整性。项目代码、说明和人工边界案例依根目录 MIT 许可证发布。此处实际观测继续遵循其来源数据政策。

下载全站原始 ZIP 后，可逐字节重新抽取。两条测次头加 333 个层共 335 行，包括行尾空格。程序按头中日期和时次选择，避免依赖归档首行位置。

```sh
curl -fL https://www.ncei.noaa.gov/pub/data/igra/data/data-por/USM00070261-data.txt.zip -o /tmp/fairbanks-station.zip
python3 data/extract.py /tmp/fairbanks-station.zip /tmp/fairbanks-excerpt.txt
cmp /tmp/fairbanks-excerpt.txt data/fairbanks-20000101.txt
```

| 名称 | 可复核标识 |
| --- | --- |
| 归档内成员 | USM00070261-data.txt |
| 当日下载归档 SHA-256 | e35dfeea6da4015a06616020387ddb0906280812b41f33f31f7977358ffce872 |
| 00 UTC 归档行（含头） | 1938134–1938291 |
| 12 UTC 归档行（含头） | 1938292–1938468 |
| 摘录 SHA-256 | cd4420e53a6f19367e337dcc046757b97e0e181c48ae37496df3c4c8631918af |

站点 ZIP 可随 NOAA 更新而变化。[原始站文件](https://www.ncei.noaa.gov/pub/data/igra/data/data-por/USM00070261-data.txt.zip) · [NOAA 产品介绍](https://www.ncei.noaa.gov/products/weather-balloon/integrated-global-radiosonde-archive)
