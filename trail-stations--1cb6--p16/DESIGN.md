# 立项与 V0

步道管理员把设备导出的分段轨迹交给制图员，希望沿步道每隔一定米数列出标记，并保留跨停录段的里程依据。2018-09-05，徒步者公开描述手持机显示两地直距的问题，回复给出在 QGIS 投影图层、沿线布点、再导出 GPX 的步骤。轨迹内插的直接需求来自这次讨论，把它用于巡检表是本项目的产品假设。[原始讨论](https://gis.stackexchange.com/questions/295068/auto-generating-waypoints-to-a-gpx-file-along-track-hiking-path-not-as-crow-f)

交付约定是 Python 3.10+ 离线命令行，读取 GPX 1.1 的轨迹段，在球面短弧上按米布桩，输出可载入 GIS 的 GPX 和能逐行对照的 CSV。保留停录边界，段末尾点与整倍间隔重合时只出一行。支持每段重起与同轨累计。以一段公开许可实测轨迹，以及反经线、折线、重复点、空段和对跖点解析样本验收。负责人 /root/p16，代码目录 trail-stations--1cb6--p16。

球面中点可能在平面经度线性平均位置的地球另一端。这是 V0 的首要失败风险。运行 `python tests/probe_v0.py`，要求真中点的两半弧长差小于一微米，且两个反例的平面中点误差均超一公里。对跖样本的向量和应接近零，生产端应报告无法唯一设站的原始边，以便使用者提供中间观测。原始输出见 evidence/v0.txt。

参照的内容均实际阅读于 2026-12-01。QGIS 的 Points along geometry 以定距及起始偏移生成带沿线距离的点；PostGIS 的 ST_LineInterpolatePoints 文档演示按线长分数重复内插并区别球体与椭球体；GPX 1.1 将每条连续记录定义为独立 trkseg。目标是直接使用米制间距、保留停录边界、交付可回查的双格式结果。[QGIS](https://doc.qgis.org/3.44/en/docs/user_manual/processing_algs/qgis/vectorgeometry.html#points-along-geometry) · [PostGIS](https://postgis.net/docs/ST_LineInterpolatePoints.html) · [Topografix](https://www.topografix.com/gpx/1/1/#type_trksegType)
