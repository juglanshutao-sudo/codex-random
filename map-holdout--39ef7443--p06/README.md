# 旧图复测簿 · Map Holdout

在 Allmaps 配准工作完成后，找出值得回到原图复测的位置。每次遮住一个控制点，只用其余点拟合一阶仿射变换，再计算该点预测位置与标记位置之间的米制偏差。输出保留原注释 ID、图像标识及遮罩，便于数字地图馆员在编辑器中重开对应的地图或附图。

## 从一次复测开始

需 Python 3.9+ 和 NumPy，安装后全部计算可离线运行。已核验环境为 Python 3.12.14、NumPy 2.3.5。以下命令从本目录运行。

```sh
python -m pip install -r requirements.txt
python map_holdout.py examples/saigon/annotation.json --origin 106.7 10.78
python map_holdout.py examples/saigon/annotation.json --origin 106.7 10.78 --out my-review
```

西贡图有 6 个控制点。若只查看全部点拟合后的残差，第 6 点最大，为 8.697 米。留出第 3 点时，其余五点预测的位置偏离 **72.534 米**，而这个点在完整拟合中的残差仅 **1.879 米**。点 3 位于其余控制点的凸包外。先在原图像素 **(10202, 2743)** 查该地物，再检查该侧附近是否有独立控制。其余点分布或地图局部变形也能产生这个现象。[完整结果](examples/saigon/review/points.csv) · [BnF 原图](https://gallica.bnf.fr/ark:/12148/btv1b530297676/f1.item)

第二个实例是 Boston Public Library 的《Boston, 1838》。8 点的完整拟合 RMSE 是 7.046 米，留出 RMSE 是 10.695 米。点 7 在图像 (1445.375, 706) 处，最大留出偏差 20.835 米。可打开 IIIF 裁片，标记位于裁片中心附近。[复测表](examples/boston/review/points.csv) · [原图局部](https://iiif.digitalcommonwealth.org/iiif/2/commonwealth:9s161b03w/1295,556,301,301/full/0/default.jpg) · [馆藏目录](https://www.digitalcommonwealth.org/search/commonwealth:9s161b02m)

```sh
python map_holdout.py examples/boston/annotation.json --list
python map_holdout.py examples/boston/annotation.json --map 9e8b16102ca3f159 --origin -71.06 42.36
```

## 同时留出相邻控制点

两枚紧挨的标记可能支持同一个局部偏移。给每枚标记指定一个以**原图像素**计的圆形半径，连同圆内其余标记暂时删除，再用留下的点预测圆心那枚标记。这个问题不同于只删除该标记时的拟合。以下示例按原始扫描分辨率选 150 像素。

```sh
python map_holdout.py examples/boston/annotation.json --origin -71.06 42.36 --neighbor-radius-px 150 --out my-boston
```

波士顿点 1 单独留出只偏 2.267 米，训练凸包包含它。150 像素圆同时覆盖点 **1、2、8**；只用剩下 5 点重拟合后，点 1 在凸包外，偏差升到 **14.544 米**，成为本轮首个回查点。点 7 的偏差则从 20.835 米降到 8.223 米。打开点 1 裁片，可在 Hancock Street 与 Derne Street 的交会处对照地物。记录显示该片区的估计依赖附近控制点；核定地物仍需复查参照底图与原图。[按邻域排序的复测表](examples/boston/review/neighborhood.csv) · [点 1 裁片](https://iiif.digitalcommonwealth.org/iiif/2/commonwealth:9s161b03w/685,1517,301,301/full/0/default.jpg)

`neighborhood.csv` 每行的 point 是被预测的点，withheld_points 是本轮移除的全部点号，training_count 是参与拟合的点数。半径边缘算入圆内。其余字段与单点表相同，rank 只比较这一半径下的有效预测。没有剩余点或少于三点时显示 insufficient_training；其余训练点近共线时显示 refit_degenerate。每轮使用原图像素距离，圆形邻域可以重叠，因此按有效圆心计算的 anchor_rmse_m 依赖点位密度。半径过大可能没有可用预测。两张图扫描分辨率不同，应按各自的控制点分布选择半径。`neighborhood.geojson` 按同一点号连接圆心标记与预测坐标，属性保留半径和移除的点号。

## 从点号回到原图

两个 CSV 的 crop_url 和两套 GeoJSON 的同名属性都指向对应标记的 IIIF 裁片。使用明确标为 ImageService2 或 ImageService3 的 HTTP(S) 服务；尺寸来自源图宽高，或旧式 SvgSelector 的 SVG 根元素宽高。以原图像素向下取整的标记为中心，每边取 150 像素，边缘截到图幅内。crop_region 是 x,y,宽,高，mark_in_crop_x、mark_in_crop_y 给出带小数的标记在裁片中的位置。无服务、无可信图幅或标记越界均保留原像素、注明原因，裁片 URL 留空。生成链接的过程可离线运行。

波士顿两个首位复测点实际返回 301×301 JPEG，并经打开检查。西贡点 3 的裁片请求按标注的 ImageService3 服务与尺寸生成，矩形为 (10052, 2593, 301, 301)，原标记对应裁片 (150,150)。本次运行环境访问 BnF 的图像请求与 info.json 均得到 HTTP 403，未确认远端渲染；可用原图页定位到原标记。[IIIF 实测记录](versions/v3/iiif-probe.json) · [西贡点 3 裁片请求](https://gallica.bnf.fr/iiif/ark:/12148/btv1b530297676/f1/10052,2593,301,301/max/0/default.jpg) · [BnF 原图页](https://gallica.bnf.fr/ark:/12148/btv1b530297676/f1.item)

## 审查自己的标注

使用单个 Allmaps Georeference Annotation 或 AnnotationPage 的本地 JSON 文件。单个标注可省略 `--map`，多项时先 `--list`，逐个 ID 选择。选择原图附近的 `--origin 经度 纬度`，同一批比较使用相同原点。新旧格式的 `properties.resourceCoords` 或 `pixelCoords` 都可用。地理坐标须为 WGS84 经度、纬度，源坐标为原始像素（向右、向下）。重复的源像素须先核实。

| 文件 | 阅读方式 |
|---|---|
| `points.csv` | 按留出偏差降序排列。point 是原 features 数组的序号，从 1 起。fit_m、held_m 分别为完整拟合和留出偏差。delta_e_m、delta_n_m 表示预测减标记。outside、inside、boundary 描述被删像素相对其余源像素凸包的位置。无效行保留且排名为空。 |
| `vectors.geojson` | 用 QGIS 以矢量图层打开。线从原标记地理位置指向留出预测地理位置，坐标均为经纬度，单位米的长度见 held_m。预测超出所声明的局部范围时仅保留表中的计算结果及状态。 |
| `summary.json` | 包含同一输入的 SHA-256、图像来源、遮罩、原标注建议变换、实际采用的模型、原点、有效分母、RMSE。same_subset_fit_rmse_m 仅统计可留出行，以便同分母对照。 |

输出必须是新目录，其父目录已存在。退出码 0 表示至少一个有效留出实验，1 表示输入可读但所有留出实验都不可辨识，2 表示参数、格式或 I/O 错误。三点可以确定一个完整的仿射变换，逐点删除却只剩两点，因此得不到独立留出误差。多个地图或附图不能共用一组控制点。

## 米制投影、拟合与适用范围

输入高程固定为零。程序按 WGS84 椭球参数 a=6378137 米、1/f=298.257223563 将经纬度转为地心地固坐标，再将相对于声明原点的差向量投影到当地东、北两个正交轴。两维都以米计。在此局部平面内比较欧氏距离。逆投影沿原点的上轴与椭球求交，取近侧解。输入点必须在原点 100 km 地心弦长以内。输出属于一个带有明确原点的局部投影。它适合一张城区地图，不能将表中距离解释成任意两地之间的大地测量距离。

源像素中心化后按照公共尺度缩放，建列 [x, y, 1]，利用 NumPy 最小二乘同时拟合东、北坐标。归一化设计矩阵的奇异值相对阈值为 1e-8。秩不足（包括近共线）时保留诊断，空值不参与 RMSE 和排名。凸包用单调链构造；近边界容差为训练点最大轴跨度 × 1e-10。RMSE 是每点二维误差长度平方均值的平方根。每次删除真的重新拟合，适用于手工标注的少量控制点。

工具始终试验一阶仿射模型。纸张变形、原测绘精度、成组错配和控制点分布都会影响结果。若原标注指定其他变换，本报告仍描述一阶试验。标注遮罩作为来源保留，未用于裁剪或几何分析。外场独立检核点与留一法所复用的控制点有不同的来源。

## 复现与源证据

```sh
python versions/v0/probe.py
python -m unittest -v
```

V0 冻结了 50 米高杠杆错位的真值试验，实际完整拟合只留下 1.149 米残差。V1 将同一问题扩展到真实标注与局部米制坐标，增加多图选择、不可辨识与凸包证据、可回到原图的两个完整算例。测试用 QR 投影矩阵的删除残差恒等式独立核对现代标注的每个偏差向量。[V0 判据](versions/v0/PLAN.md) · [V0 原始数值](versions/v0/result.json) · [V1 输出](versions/v1/test.txt) · [需求、对照与数据出处](research/REFERENCES.md)

V2 修复跨日期变更线的 GeoJSON。短矢量若跨越 ±180°，一个 MultiLineString Feature 按方向容纳两段，跨线纬度按展开后的经纬度线段插值。恰好落在 ±180° 的端点采用同一侧的等价经度。表中米制向量使用原始局部平面计算。[初审](docs/reviews/practical-v1.md) · [复现](versions/v2/reproduced-before.txt) · [修复后原探针输出](versions/v2/replay.txt)

V3 增加固定像素半径的邻域留出及逐点 IIIF 裁片。波士顿和西贡对应的已保存输出分别使用 150、2800 像素半径。[V3 验证记录](versions/v3/README.md) · [两代 IIIF 参数规范](https://iiif.io/api/image/)
