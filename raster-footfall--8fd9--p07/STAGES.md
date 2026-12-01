# 阶段与复验

| 阶段 | 类型 | 本阶段变化 | 判据、观测和剩余问题 |
| --- | --- | --- | --- |
| V0 核心风险试验 | 实质迭代 | 构造包含两个非零交叉项的 PGW 与原始 PNG。先手算原点、外缘及对角，再单独调用 GDAL。 | 三点须完全相符。首格中心 (400000,3800000)、左上外缘 (399998.25,3800000.5)、右下外缘 (400078.25,3799992.5) 均吻合。[原始记录](evidence/v0.txt) |
| V1 完整实现 | 实质迭代 | 加入十进制精确反算、边界归属、尺寸读取与同名发现、角点对照、退化诊断、WGS84 局部多边形、实物演示和端到端测试。 | 10 项测试通过。GDAL 两个栅格共 8 个外角及 12 个正反算点，正算误差 0，最大反算差 2.4×10⁻¹⁰ 像元。投影重投影和经线裁切仍有深化空间，待独立评审。[测试](evidence/v1-tests.txt) · [对照](evidence/v1-gdal.txt) |

负责人于 2026-12-01 UTC 在 Linux、Python 3.12.14、GDAL 3.10.3 上执行。核心功能始终可用手输尺寸复现，独立数值对照需要 GDAL。测试包含人工真值、随机可逆矩阵、输入格式、双精度可分辨度、半开像元边界以及真实命令行退出行为。原始 oracle 逐点保留 GDAL 输出；误差采用同一原生坐标单位或像元单位的欧氏距离。

```sh
python3 -B checks/v0.py
python3 -B -m unittest discover -s checks -v
python3 -B checks/oracle.py
python3 footfall.py --image examples/egm96.tif --crs OGC:CRS84 geojson
```

图例可用 `python3 checks/plot.py` 重绘，需要 Pillow 及 Debian 的 Noto CJK 字体。也可直接打开仓库中的 PNG。
