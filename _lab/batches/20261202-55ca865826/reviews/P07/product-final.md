# P07 浅滩双栅 · 产品终验

**结论：支持在声明的 BAG 1.x 配对审计范围验收 V3。** 真实原生节点在严格阈值附近的漏报已关闭。V3 压缩导出在所测整块 NOAA 瓦片上逐节点等价，且保留原始分层位置。

独立评审 `/root/field_review` 受 `/root` 指派，未参与实现。2026-12-03 核对并解包 V2 提交 `8b81341e4682127434c4c096cd1db5fb59bddaa2`、树 `04180de87083d4cc17cd03009662a5373842603e` 及 V3 提交 `1b2865b0aa66145646aec5e1095154774a710174`、树 `fc27e2cb521794fe329286615819f7ca88823024`。Linux、Python 3.13.5、h5py 3.16.0、NumPy 2.2.4、pyproj 3.7.1、GDAL 3.10.3；运行时使用 `PYTHONPATH=/tmp/p07-wheels/extracted /usr/bin/python3`。读了阈值边界及行段连通实现，在两版跑初验探针，在 V3 跑 `scripts/verify.py`、`scripts/verify_threshold.py`、`scripts/verify_stream.py --previous 冻结V2的shoal.py` 和 `product/final-probe.py 新输出目录`。

| 核查 | 实测 |
| --- | --- |
| 真值与阈值 | NOAA 的 fine-2-3 原生 row=8、col=22，实际误差 25.67462158203125 米，V2/V3 对 25.6746215 命中。另在 V3 对精确值的两边给超出 binary64 可表示差异的十进制阈值，较低、等于、较高分别为 1、0、0。 |
| 实样与坏值 | 两版新导出的 VR 文件均有 40 层、179 节点、158 个区域。派生缺值仍在原始行列，原高程 −349.5903015136719 保留。 |
| 紧凑表逐节点还原 | 从真实 995×591 定宽 HDF5 数组直接构造“有高程、有误差且误差大于零”的位图。独立运行 block=37 的行段导出、重开 CSV 并按半开列范围解压，1,183 段重建 175,668 个节点，与原数组逐格比较相异 0，9 个区域汇总数一致。已有输出路径再次使用返回 2。 |
| 密集输入 | 在本机新进程复跑完整版 V2/V3，真实固定瓦片六个成品逐字节一致（84,248,913 字节）。Linux 峰值 RSS 为 177,628 / 60,244 KiB。V3 行段和区域输出分别占 120,568 和 17,677 字节。4,194,304 节点的合成密集层归入一个四邻接区域；跨分块桥接和对角触碰另有点级 BFS 对照。 |

NOAA D00158 支撑固定/可变两类交接实样；GDAL BAG 原生子层查询提供独立的尺寸、中心和双波段算例；Open Navigation Surface 约束细层中心的归属和打包顺序。项目在这些参照上补充配对异常、原生位置与可压缩区域。面积为节点支撑估算，调查和软件组合有限。V3 把中间连通信息写到本地 SQLite，完整点输出仍消耗成比例的成品磁盘空间。RSS 数字限本机和该两次运行。BAG 2 替代元数据、签名认证和航海适用性未获本评审验证。[NOAA](https://www.ngdc.noaa.gov/nos/D00001-D02000/D00158.html) · [GDAL](https://gdal.org/en/stable/drivers/raster/bag.html) · [BAG VR 规范](https://bag.readthedocs.io/en/master/fsd/FSD-Extension-VRGrid.html)

[初验](product.md) · [V2 回放](product/v2-regression.txt) · [V3 回放](product/v3-regression.txt) · [逐格复核探针](product/final-probe.py) · [位图结果](product/v3-boundaries.txt) · [本机进程对比](product/v3-density.json)
