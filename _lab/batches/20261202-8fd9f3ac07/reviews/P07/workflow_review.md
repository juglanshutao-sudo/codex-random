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

## 冻结版本复审 · 通过

签署人：`/root/workflow_review`，2026-12-02 UTC。初次复审提交 `4295ed3acb64164f3f5377845cffab2d5e29d284`。V3 的 `window` 能接受分辨率为 `1e-100` 的 2×2 源图，但 `window 0 0 1 1` 将系数展开成超过旧输入限制的十进制行，子图 `inspect` 返回 2。我向负责人报告后，重新从 `1aa1fa70d3f13b39958ff239078756365b8e850c` 解包完成以下复审。

- 用上文 2900×2200 斜切图测试 `inspect → outer_corners_xy_decimal → locate`。UL 正确返回 [0,0]；UR、LR、LL 均在外部。用 `pixel → xy_decimal → locate` 回读行 130.5 的三个列值 400.499999999999、400.5、400.500000000001，归属依次是 [400,131]、[401,131]、[401,131]。下边界 (0,2199.5) 归在外部，中心 (2,5) 仍为 [2,5]。
- 分别对分辨率为 `1e-100` 和 `9e100` 的 40×40 图执行 `window 20 20 3 3`，再从子图执行 `window 2 2 1 1`。两级产生的文件均由同一 CLI 重新读取，末级 (0,0) 与原图 (22,22) 的精确字符串完全相同，分别为 (2.2×10⁻⁹⁹, −2.2×10⁻⁹⁹) 和 (1.98×10¹⁰², −1.98×10¹⁰²)。
- 独立选取两个有旋转的裁切窗口，分别检查新图的首末像元中心、尺寸、六个 GDAL 仿射系数。9×8 窗口得到 [400020.75,3,0.5,3800001.5,1,−2]，图像最右下的 1×1 窗口得到 [400074.75,3,0.5,3799993.5,1,−2]。两者与 GDAL 的 VRT 结果逐项相等。
- `python -B -m unittest discover -s checks -q` 通过 13 项；`python -B checks/oracle.py` 再次通过 8 个角点和 12 个对照点，最大反算误差 2.4×10⁻¹⁰ 像元。

```sh
python -B footfall.py --image examples/tilted.png window 7 3 9 8 > window.wld
python -B footfall.py --size 9 8 --world window.wld inspect
gdal_translate -q -of VRT -srcwin 7 3 9 8 examples/tilted.png area9.vrt
gdalinfo -json area9.vrt
```

已验收精确字段驱动的坐标交接及原分辨率整数裁切。浮点字段继续用于 GIS 展示；在刚好位于分界线的点上，归属复验须按产品文档使用十进制字段。本轮不含坐标系重投影和不同分辨率的重采样。
