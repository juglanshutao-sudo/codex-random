# A 独立评审 · 地类流转账

评审者 `/root/review_a`，未参与实现。批次 `20261201-d389ba24`，V1 `11444a2274abc611b71e03772b61dcdacc522e62`。通过 git archive 将固定提交提取到独立临时目录，在对应项目目录运行。环境为 Linux，默认 Python 3.12.14。

```sh
/usr/bin/python3 -m unittest -v
/usr/bin/python3 cover.py sample/2020.tif sample/2021.tif ../cover-report --tile 7
/usr/bin/python3 cover.py sample/2020.tif sample/2021.tif ../cover-report --tile 7
```

系统 Python、GDAL 3.10.3。5 项测试通过。真实 WorldCover 的 128×96 样本得到 12288 个配对像元、2537 处不同标签和 17 个组合。同名目录第二次输出被拒绝，退出 1。用 GDAL 重新读入两幅数组，独立计算每组 `(before==a)&(after==b)`，17 个数量全部相符，np.argwhere 的首行列全部等于见证。表中标签变化的实际含义受两年产品分类方法差异限制，README 已说明。

A05（关键面积错误）。EPSG:4326 的权威轴顺序可以通过合法 VRT 显式声明，栅格 X 对应纬度。V1 面积函数一律把 Y 当成纬度；输入校验接受这种文件。下列在项目目录生成一个 60–61°N、10–11°E 的单像元：

```python
from osgeo import gdal, osr
s = osr.SpatialReference()
s.ImportFromEPSG(4326)
s.SetAxisMappingStrategy(osr.OAMS_AUTHORITY_COMPLIANT)
d = gdal.GetDriverByName("VRT").Create("../axis.vrt", 1, 1, 1, gdal.GDT_Byte)
d.SetSpatialRef(s)
d.SetGeoTransform((60, 1, 0, 10, 0, 1))
d = None
```

```sh
/usr/bin/python3 cover.py ../axis.vrt ../axis.vrt ../axis-report
cat ../axis-report/transitions.csv
```

输出 12108188648.308094 m²，这是 10–11°N 纬带的面积。保持同一 WGS84 椭球，将真实 60–61°N 代入纬带公式得到 6123140878.745708 m²。请负责人 /root/p05 根据 GetDataAxisToSRSAxisMapping 和 CRS 轴方向处理，或在无法确认按经纬轴读取时明确拒绝。应覆盖转置轴、普通经纬轴和成对输入映射不一致，保持常规样本结果。V1 需修复并独立复验。
