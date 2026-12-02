# 样本来源

2020.tif 与 2021.tif 为同一空间窗口的裁片，保留原始整数类别码，影像来自 ESA WorldCover N51E003，左上源像元 (9200, 35000)，宽128、高96。像元列、行从零起算。样本对应比利时根特附近。两期使用不同算法，异类面积综合了制图差异与可能的地表变化，不能解释成实地变化率。

© ESA WorldCover project 2020 / Contains modified Copernicus Sentinel data (2020) processed by ESA WorldCover consortium.
© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium.

数据许可为 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。裁切、DEFLATE 压缩由项目负责人执行。原数据为 Zanaga et al., [ESA WorldCover 10 m 2020 v100](https://doi.org/10.5281/zenodo.5571936) 与 [ESA WorldCover 10 m 2021 v200](https://doi.org/10.5281/zenodo.7254221)。[ESA 数据说明与产品手册](https://esa-worldcover.org/en/data-access)

在空目录复取，可用 GDAL 3.10.3 执行下列命令（联网）：

```sh
for spec in v100/2020 v200/2021; do
  ver=${spec%/*}
  year=${spec#*/}
  GDAL_DISABLE_READDIR_ON_OPEN=EMPTY_DIR gdal_translate -q -srcwin 9200 35000 128 96 -co COMPRESS=DEFLATE \
    "/vsicurl/https://esa-worldcover.s3.eu-central-1.amazonaws.com/$spec/map/ESA_WorldCover_10m_${year}_${ver}_N51E003_Map.tif" "$year.tif"
done
```

按行读取一波段未经压缩的 Byte 像元，SHA-256 分别为 `fb64882fe190101503ac23964839f96be0a78070f53e24b50a40b062f29be8de` 与 `d9a145d6656d9870a9d9f22e24300a3b0d97b5363f4add145941347c94bd8045`。类别包括 10 树木、30 草地、40 农田、50 建设用地、80 永久水体。
