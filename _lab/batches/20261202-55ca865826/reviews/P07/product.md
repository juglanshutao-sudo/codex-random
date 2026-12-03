# P07 浅滩双栅 · 独立产品评审

## V1 初验 · 2026-12-03

评审人 `/root/field_review` 由 `/root` 指派，未参与项目实现。核对提交 `1be16f40fd85721c732a137d49dc97fa97d8ba72` 的项目树 `c1fff0dd1555a6f35abf7ecdeb2d43ac22aa6770`，从树归档运行。Linux、系统 Python 3.13.5、h5py 3.16.0、NumPy 2.2.4、pyproj 3.7.1、GDAL 3.10.3，轮子由 `PYTHONPATH=/tmp/p07-wheels/extracted` 提供。已读登记、README、样本和许可、`native_bag.py`、`shoal.py`、验收脚本和 V0/V1 证据。3 份 BAG 输入校验通过。

NOAA D00158 的固定/可变分辨率栅格可直接交接。运行 `scripts/verify.py`，其实际调用 GDAL 核对原生子层、步长和行列，并重建 18 个导出文件，结果与演示一致。独立跑 VR 实样阈值 25 米，重新打开 CSV 得到 40 层、179 个异常节点、158 个连通片，GeoJSON 中也有 179 个特征。再用 bbox 仅选中派生件 `fine-2-3` 的 row 8、col 22，重开 CSV 得高程 −349.5903015136719、误差填充值 1000000，`ogrinfo` 读到 WGS84 单点 (−80.020988,25.299327)。两份 NOAA 瓦片参考系不同，源 XML 的用途限制和投影信息均保留。

**实际原生节点在严格阈值附近漏报。** 使用上述 bbox 与真实原件，传入 `--threshold 25.6746215`。报告中的 uncertainty_min/max 均为 25.67462158203125，且只有一个配对节点，`over_threshold=0`，导出的异常明细为空。源值比用户输入高约 0.000000082 米。问题在 `shoal.py` 第 95 行用 float32 数组与 Python 标量直接比较；当前 NumPy 在比较前将阈值舍入至数组精度。差值小于测绘精度，但它造成了人可按导出数值直接复算的自相矛盾，也与“严格大于”的查询契约相悖。验收需以原节点为准，分别测试刚小于、等于、刚大于的三个阈值，保持分块无关性与源数据原精度。

| 参照 | 对交付物的实际验证与差距 |
| --- | --- |
| NOAA NOS D00158 | 输入是调查公开瓦片，派生单点故障独立标注，源 XML 保留非独立航行产品限制。仅这一次调查的两个瓦片有实样支撑。[调查页](https://www.ngdc.noaa.gov/nos/D00001-D02000/D00158.html) |
| GDAL BAG 驱动 | 子层名称、反向栅格行号及节点的双波段值可用 `gdalinfo` / `gdallocationinfo` 验证。原生细层身份和缺值节点有助于交接；源 GDAL 支持更多元数据结构和插值模式。[驱动](https://gdal.org/en/stable/drivers/raster/bag.html) |
| Open Navigation Surface | 规范明确细层西南偏移严格为正，节点中心可在父格东、北边界。实现按此定位、裁切代表面积，避免重复计入父格。面积是节点支撑的估计，认证、追踪表和签名验证超出当前声明。[VR 网格数据模型](https://bag.readthedocs.io/en/master/fsd/FSD-Extension-VRGrid.html) |

在归档根用所载 Python 运行 `/path/to/product/probe.py /tmp/new-p07` 即生成三个独立结果目录。V1 结论为真实栅格、位置及缺值路径通过，严格阈值结果有可复现的单节点漏报。[评审探针](product/probe.py) · [实测输出](product/v1.txt)
