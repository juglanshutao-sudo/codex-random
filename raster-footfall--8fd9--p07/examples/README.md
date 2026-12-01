# 样本来源

`egm96.tif` 是 NGA EGM96 全球 15 角分大地水准面模型的 12×8 原始浮点窗口。数据通过本机 Debian 的 PROJ 数据文件 `/usr/share/proj/egm96_15.gtx` 取得，只裁切和封装格式，格值未经插值。PROJ 对 NGA EGM96 网格标明 Public Domain。此窗口用于检查实际栅格的水平定位；边缘由采样点向外扩张半格，代表本工具采用的栅格覆盖约定。来源核对日 2026-12-01 UTC。[PROJ 数据来源与许可](https://cdn.proj.org/us_nga_README.txt) · [NGA 模型入口](https://earth-info.nga.mil/?action=wgs84&dir=wgs84)

```sh
gdal_translate -q -of GTiff -co TFW=YES -srcwin 1152 232 12 8 /usr/share/proj/egm96_15.gtx examples/egm96.tif
gdalinfo -checksum examples/egm96.tif
```

原始 GTX 的 SHA-256 为 `c02a6eb70a7a78efebe5adf3ade626eb75390e170bb8b3f36136a2c28f5326a0`，本次 TIFF 为 `134b3b9eda2e7f85d114572645c97675e3c6d0317ae009fb0a06ad067bb46a25`，GDAL 波段校验值为 64236。不同 GDAL 版本重新封装时文件摘要可变化。

`tilted.png` 是负责人绘制的 24×16 灰度格网及折线。随附 PGW 采用人工构造的旋转与错切，坐标 (400000,3800000) 为数值实验原点；该示例不对应一处已测量的地物。
