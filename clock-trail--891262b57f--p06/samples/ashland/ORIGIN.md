# Ashland · 公开实录轨迹的留出检验

## 原始资料和重建

Team TopoGrafix 公布了 2002-04-21 美国马萨诸塞州 Ashland State Park 的 Rockbuster Duathlon GPS 记录。上游说明写明参赛者在山地自行车赛段携带 eTrex Venture。资料页列有 11 条轨，LAP 1 对应第一圈。TopoGrafix 的另一个 Middlesex Fells 样例含航点和计划路线，实查没有时间轨；本实验选用 Ashland 的实际轨迹。[活动与轨迹说明](https://www.topografix.com/team/view.asp?gpx=ashland.gpx) · [公开 GPX 下载](https://www.topografix.com/team/view.asp?action=download&gpx=ashland.gpx) · [样例索引](https://www.topografix.com/gpx_sample_files.asp)

2026-12-01 获取的原 GPX 为 49,683 字节，SHA-256 为 `002ff455c8454a402876b4af583c2e01fa6c2544937d5864f225d4bae20be5b7`。选取文档顺序第 6 条轨的第 1 段，点号 41 至 57（含端点，均从 1 起算）。区间从 14:36:46 到 14:39:26 UTC，相邻记录差 10 秒。仅摘录公开的 UTC、经度、纬度数值。随附 GPX 去掉人名、航点、联系方式、高程与自由文本。上游站点保有原资料，本项目的 MIT 许可仅覆盖原创代码、说明、合成样例。本目录公开观测数字按上述来源归属，不对上游 GPX 整体作重新授权。

`support.gpx` 使用奇数点，共 9 点。`held_positions.csv` 保留偶数点，共 8 点。公开 CLI 定位只获得前一份，评分程序才读取后一份。可先从上面的 GPX 下载链接保存原始文件，再执行：

```bash
python3 -B experiments/extract_ashland.py /tmp/ashland.gpx /tmp/ashland-extract
diff /tmp/ashland-extract/support.gpx samples/ashland/support.gpx
diff /tmp/ashland-extract/held_positions.csv samples/ashland/held_positions.csv
```

## 模拟的相机和检验照片

`photos.csv`、`anchors.csv` 和两份 checks 文件均为作者构造。没有现场相机、真实摄影者、图片或实际读钟观测。给每个留出 GPS 时刻创建一个模拟快门读数，固定 UTC−04:00，再使相机快 2 秒。拟合锚点取 3 个独立时间位置，两次检验观测的时间均未参与拟合；此处“留出”指数据角色独立，不能证明现场观测的独立性。

正对照中，两个独立读钟参考比模型预测分别晚 0.020 秒与 0.100 秒，各参考的界为 0.05 秒；模型界为 0.15 秒。负对照只给第二个检验参考额外增加 3 秒。这样可检验一次局部模型矛盾是否会让对应时间段的照片退出位置图层。

## 评分与结果

评分程序用平均地球半径 6371008.8 米及半正矢公式，逐个计算插值点到原始留出 GPS 点的球面距离。比较方法取较早支撑点位置；本例每次快门都在相邻两点中央，两边等距时固定取前。保留到毫米仅为重复计算比对。绝对真值未知，原接收机也存在误差。单一短赛段与 8 个留出点不能概括接收机精度、其他地形或任何真实摄影系统。

本段插值中位偏差 5.764 米，最大 16.962 米，取前点基线的中位偏差 19.852 米。正对照定位 8/8；负对照的第二个检验残差 −3.100 秒，超出 ±0.200 秒的允许范围，对应区间 4 张照片转为人工复核。原始逐点对照见 [距离记录](../../evidence/v3-distance.json)。
