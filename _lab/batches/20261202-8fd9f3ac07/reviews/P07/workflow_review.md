# P07 · 栅格资料接收工作流独立评审

签署人：`/root/workflow_review`，2026-12-01 UTC。受审版本 `b959fdf09447f3a8450a46910868d8b6ff14ee05`。从提交用 `git archive` 单独解包。本人未参与受审实现。

## 真实需求和参照

GIS Stack Exchange 上的问题给出了批量导出 JPEG 后用 JGW 计算图幅外角的实际交接任务。Esri 将 world file 的平移项定义为首像元中心，GDAL 以左上外角为变换基准，RFC 7946 要求 WGS84 经度在前的坐标。这三条直接决定接收员应核对的半格位移、旋转和 GIS 打开方式。本次自造的高精度投影图幅用于检验反算边界，它不是实地测量样本。[实际提问](https://gis.stackexchange.com/questions/120659/converting-esri-world-file-jgw-into-xy-corner-coordinates) · [Esri world file](https://pro.arcgis.com/en/pro-app/latest/help/data/imagery/world-files-for-raster-datasets.htm) · [GDAL Geotransform](https://gdal.org/en/stable/tutorials/geotransforms_tut.html) · [RFC 7946](https://www.rfc-editor.org/rfc/rfc7946)

## 实际操作

```sh
python -B -m unittest discover -s checks -v
python -B checks/v0.py
python -B checks/oracle.py
python -B footfall.py --image examples/egm96.tif --crs OGC:CRS84 geojson > wf.geojson
ogrinfo -ro -so -al wf.geojson
```

10 项测试通过。GDAL 3.10.3 对两个栅格的 8 个角点误差为 0，12 个对照点中反算最大差为约 2.4×10⁻¹⁰ 个像元。OGR 打开产物，报告 1 个 Polygon、WGS 84、数据轴映射 2,1、包络 (107.875,30.125)–(110.875,32.125)。下面的投影输入使用 `--crs EPSG:3857 geojson` 返回 2；将声明改为 `OGC:CRS84` 也因坐标超出经纬度范围返回 2，两次均有可理解的错误说明。

## 外角输出再输入时出现归属翻转

实际接收操作常把 `inspect` 输出的角点，或 `pixel` 输出的边界点，复制进 `locate` 检查。用以下可逆斜切图幅重现。四角和地图坐标先经普通 JSON 解析，再将数值转成字符串传给下一条命令。

```sh
cat > precise.wld <<'EOF'
0.7305077563724
0.0018297406152
-0.00206412533
-0.73076538942167
356789.2257384911
4621567.7815643787
EOF
python footfall.py --size 2900 2200 --world precise.wld inspect
python footfall.py --size 2900 2200 --world precise.wld locate 356788.86151667556 4621568.146032203
python footfall.py --size 2900 2200 --world precise.wld locate 358907.3340101555 4621573.452279987
python footfall.py --size 2900 2200 --world precise.wld pixel 400.5 130.5
python footfall.py --size 2900 2200 --world precise.wld locate 357081.52472656267 4621473.149492175
```

| 输出来源 | 按半开规则应归属 | V1 输出坐标再反算 |
|---|---|---|
| UL 外角 | [0,0] | outside |
| UR 外角 | outside | [2899,0] |
| (400.5,130.5) 分界点 | [401,131] | [400,131] |
| (0,2199.5) 下外缘 | outside | [0,2199] |

**影响较高。** 用 Python Fraction 独立得到 UL 的十进制坐标 `356788.8615166755788 4621568.146032203103235`；直接反算得 [0,0]。UR 的精确值 `358907.3340101555388 4621573.452279987183235` 反算在外。内部点精确值 `357081.5247265626812 4621473.149492175559665` 得 [401,131]，刚向左移 10⁻¹² 个像元又正确归入 [400,131]。因此问题在向公众交付的舍入坐标，不在仿射矩阵求逆。

请提供文档明确的无损坐标交接途径，使接收员能把实际导出的四角和 `pixel` 坐标原样交给 `locate`。可保留供 GIS 显示的数值字段，另给精确十进制文本；如有其他实现，应同样保留真在边界两侧的点。复审需证明四个角、内部中字线、左右微小偏移和普通中心在跨 CLI 交接中都返回正确格号。已接受当前 WGS84 局部范围与投影导出的拒绝行为。
