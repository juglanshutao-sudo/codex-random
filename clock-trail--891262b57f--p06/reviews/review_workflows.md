# P06 · 相机时钟校准 · 独立工作流复核

目标为外业照片归档者核对校时依据并导出有时间支持的地图点。项目 clock-trail--891262b57f--p06，提交 `7a392e184db5d024fac668ad84e8b4296b7b9ada`。审查者 `/root/review_workflows`，未参与项目实现。2026-12-01，Linux，Python 3.12.14。按 git ls-tree 中的 Git blob 标识核实每个文件并复制到独立暂存目录。

阅读 clocktrail.py 的时间解析、Clock.predict、Run.position、correlate、GPX 分段和批量导出。运行 `python -B clocktrail.py --photos samples/photos.csv --anchors samples/anchors.csv --gpx samples/transect.gpx --out ../../sample06`。原始输出为 `3/9 located`，三个保存的文件与 evidence/v1-demo 逐字节相同，复核表中 DC_0042 的 UTC 为 00:00:20.004000Z，GeoJSON 坐标顺序是经度 -180.0、纬度 -16.4。DC_0046 保留了两个候选段。`python -B -m unittest -v` 报告 10 tests OK。自制经度 -181° 的 GPX 导出返回 2，原始诊断为 `gpx1/1/1/1: coordinate outside range`，没有产出该批目录。

**OPEN，判定边界**。以 2026-12-01 零时为起点，两个相机锚点相隔 10 s、参考锚点相隔 10.000001 s，两个锚误差均为 0，待定点处在相机时间 5 s，单点 GPX 仅覆盖精确的 5 s。线性真值为 5.0000005 s。运行 `python -B clocktrail.py --photos ../../gpsphotos.csv --anchors ../../gpsanchors.csv --gpx ../../gpsedge.gpx --out ../../gpsedge` 却报告 `1/1 located`，复核行显示 `corrected_utc=2026-12-01T00:00:05Z, drift_ppm=0.1, clock_bound_s=0.0, gap_s=0.0, latitude=35.0, longitude=-80.0`。原因为先用 round 舍去半微秒，再用零宽窗口查询。建议使用精确有理数做覆盖判定，或将展示时间的舍入残差并入误差上界，重新测单点与恰好命中整微秒的对照。

**文档歧义**。同一份 photos CSV 增加 observer=boat-01，saved review.csv 与 GeoJSON properties 中均无 observer。README 同时写了“保留额外列”和“程序仅提取下列必填字段”。应澄清“输入允许额外列，输出仅含所列字段”，或真正将额外证据透传，同时处理字段冲突。

样例与输入错误流程通过；亚微秒边界需作者修订后重新独立复核。评估以合成时间和轨迹为限，未校验真实相机或绝对空间精度。
