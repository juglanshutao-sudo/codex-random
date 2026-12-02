# 依据与署名

| 资料 | 可核对的事实 | 对本项目的影响与差距 |
| --- | --- | --- |
| [GraphHopper 用户 geolives，2024-04-11](https://discuss.graphhopper.com/t/map-matching-api-raw-snapping/8598) | 对方实际在自托管服务上处理行走和骑行轨迹，希望保留真实经过的道路；预设活动偏好有时会改走其他路线。 | 原始观测、最近边、路网解和备选都可检查。这是一个有出处的使用场景，未做用户规模或付费意愿调查。 |
| [Newson 与 Krumm，SIGSPATIAL 2009](https://www.microsoft.com/en-us/research/publication/hidden-markov-map-matching-noise-sparseness/) | 作者用 HMM 将传感器噪声与道路连通关系结合，并研究降采样和噪声对车辆实验的影响。 | 复现距离型观测与转移的思想，新增显式标注训练与整段换边复核。原论文的西雅图路网及数据未打包。 |
| [Leuven.MapMatching，DistanceMatcher](https://leuvenmapmatching.readthedocs.io/en/latest/classes/matcher/DistanceMatcher.html) | 实现比较相邻观测距离与路径距离，并支持非发射状态和稀疏候选搜索。 | 本作保留全部小图候选、按端点最短路度量空档、给出精确的逐点完整路径分差。尚不支持大城市的索引和剪枝。 |
| [GraphHopper map-matching CLI](https://github.com/graphhopper/graphhopper/blob/master/map-matching/README.md) | 命令行可将 GPX 与本地路网匹配，按候选位置计算路径。 | 本作保留离线可重放的文件流程，使用局部米坐标、可编辑的训练标签和模型版本；大范围 OSM 和 GPX 导入仍需外部转换。 |

## 实际测量数据

[Amazon Science Precision GNSS 固定版本](https://github.com/amazon-science/precision-gnss/tree/264270abf9d48fb38068e250f504bed9abd48f40) 发布了四次机构研究车辆对近似相同线路的测量，包含实验接收机和参考接收机。引用 ABM Musa、Chris Baker、Emre Eftelioglu、Amber Roy Chowdhury，*High-accuracy GNSS Localization with Low-cost*，ACM SIGSPATIAL 2022。数据依据 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 使用。上述署名与许可也适用于派生样例及其测评结果。

`examples/public-drive.json` 是公开原始记录的节选与转换。使用 01 号行程的参考接收机形成 12 段局部路网，02 号行程训练，03 与 04 号行程按整段留出。将三次实验接收机的记录每 0.5 秒取一个，同步的参考接收机最靠近的路段提供代理标签。截取交叠走廊，舍去日期和经纬度，保留单位米的局部坐标；参考坐标在样例中可查。地图由走过的路线构建，只代表这个测量走廊。各路段是几何分段并非权威道路编号，不能用于测量实际道路选择正确率。

原归档 SHA-256 为 `b7b8a2d878026605d59aa87fbdb88f77e3650b102d59e43fbba8575d583df91e`。首次再提取可从固定版本下载 [trajectories.zip](https://raw.githubusercontent.com/amazon-science/precision-gnss/264270abf9d48fb38068e250f504bed9abd48f40/trajectories.zip)，执行 `python real_extract.py trajectories.zip public-rebuilt.json`，再运行 `cmp public-rebuilt.json examples/public-drive.json`。日常训练和重放直接使用随附 JSON，无需联网。

虚构步道和合成轨迹均由本项目生成，使用无地理原点的米制坐标与公开种子。所有步道实验均以 synthetic 标注。算法在 Python 标准库中独立实现，示意实测图使用 Matplotlib 从运行结果绘制。资料检索与许可证核对完成于 2026-12-01（UTC）。
