# 河口守望 · The Estuary

一只白鹭站在潮滩上，一盏朱红色的灯从鸟冠旁经过。向三面镜之间稍稍转动视线，近处的芦苇先扫过鸟身，远岸缓缓闭合成环。这组三联图由同一座四层纸景剧场生成。

![三联版画《眺望》《渡水》《回潮》](evidence/estuary/edition.png)

看鸟喙和灯的距离，再看脚下潮线如何接成六边形。[《眺望》](evidence/estuary/plate-01.png) · [《渡水》](evidence/estuary/plate-02.png) · [《回潮》](evidence/estuary/plate-03.png)

## 印一套自己的版

Python 3.11+。本项目包含创作源码、可编辑场景、印样和像素级追踪证据。预先安装固定版本的 NumPy 和 Pillow 后可完全离线重印。输出参数指向一个新的目录。

```sh
python -m pip install -r requirements.txt
python edition.py examples/estuary.json /tmp/estuary-edition --width 720
python -m unittest -v
```

复制 [场景](examples/estuary.json)，把第一幕的 span 从 3.85 改到 2.5，鸟身会放大，周边折返的数量会减少。将 lantern 的第一个坐标改为 0.20，可以把灯移向鸟喙另一侧。seed 控制水纹、星点、岸纹与芦苇笔触。mirrors 的三个顶点逆时针排列，连边依次编号 A、B、C。每幕的 origin 是前端针孔的 XY 坐标，aim 是中心射线每前进一个 z 单位的 XY 位移，span 是整幅图宽的斜率跨度，roll 以度为单位。各幕共用同一批纸景与镜面，允许一至六幕。

每幕生成有版边的彩色 PNG、逐像素的对象号与反射阶数单通道 PNG、着色的阶数印样。输入宽度 160–2400 像素，默认 720。manifest.json 给出图场宽高、对象码、每阶像素数，以及每个实际出现的“对象×阶数”组合的一条代表射线。像素坐标从图场左上方起算，排版边框在图场之外。两张原始灰度图按字节读数。对象号 0–3 为远岸、白鹭、灯、芦苇；4 为理想镜面无唯一法线的顶角，5 为反射预算耗尽。

| 版 | 图场 | 实际阶数 | 白鹭像素 | 路径样本 |
|---|---:|---:|---:|---:|
| 眺望 | 720 × 526 | 0–4 | 21,442 | 15 |
| 渡水 | 720 × 526 | 0–7 | 29,647 | 25 |
| 回潮 | 720 × 526 | 0–6 | 28,650 | 22 |

![《渡水》的反射阶数，形状边缘对应提早命中的纸景](evidence/estuary/plate-02-order-proof.png)

浅米色表示直视，第一阶至第七阶依次为黄、橙、砖红、紫褐、蓝灰、深青和灰绿。阶数图中的鸟形、芦苇形剪影标记它们比后景更早截住了光线。[完整轨迹与计数](evidence/estuary/manifest.json)

## 镜筒与制版

chamber.py 在固定 z 的镜筒截面维护 XY 和斜率。每次先比较射线抵达纸景与抵达三条镜面的距离，到镜面时保留切向速度并反转法向速度。穿过透明处继续前进。芦苇、鸟、灯、远岸的轴向位置依次为 0.68、0.97、1.27、1.45。先命中镜角或到达 48 次反射预算时，记录独立的终点码。scenery.py 手绘四层纸景的轮廓和笔触。edition.py 分条渲染，依反射次数略收暗油墨，再加纸边和标题。所有印样使用像素中心的射线；细纹锐度受 900 像素源纸景采样限制。

两个难点是光线从镜面离开时立即重撞的数值误差，以及透明道具在不同深度对同一背景产生的遮挡。以右等腰三角形可展开成方格的独立解核对 400 条射线端点，再分别检查对角顶点、一次反射和透明遮挡。艺术验收要求三幅成品采用同一个场景，能辨认白鹭、灯与潮滩，阶数分层晚于或早于哪一块纸景可由真实路径重建。默认三幅合计 1,136,160 个像素，均有明确的常规物体命中。

## 借鉴与边界

- Philip Carpenter 约 1820 年制造的布鲁斯特万花筒，馆藏目录列出十三块物片。借鉴其更换、重看同一组物片的观看方式，将物片拆到不同深度。查阅的是器物记录，没有操作实物。[Science Museum Group, 1918-112](https://collection.sciencemuseumgroup.org.uk/objects/co3823/brewsters-patent-kaleidoscope-by-philip-carpenter-birmingham-england-1820-kaleidoscope)
- Alexandra Exter 1930 年《Maquettes de Théâtre》中的轻歌剧舞台设计以 pochoir 孔版印成。借鉴剧场模型在纸面上成套出版的形式，以大片套色和少量排线构成自己的河口布景。查阅馆藏媒材、版面尺寸及系列；图案、动物与版式均自行绘制。[The Metropolitan Museum of Art, 1970.721.7](https://www.metmuseum.org/art/collection/search/421991)
- Pharr、Jakob 与 Humphreys 在《Physically Based Rendering》第四版第 9.3 节分解镜面的平行和垂直分量。本项目按入射行进方向采用 d−2(d·n)n。读过矢量推导和 Reflect 函数；玻璃厚度、表面散射及真实测光不在本印版的模型内。[Specular Reflection and Transmission](https://www.pbr-book.org/4ed/Reflection_Models/Specular_Reflection_and_Transmission)

程序与图形为批次 20261201-7e91ac 负责人 P10 原创；没有下载或嵌入参考图。NumPy 采用 BSD 许可，Pillow 采用 HPND 许可，标签使用 Pillow 自带的字体。

## 迭代记录

| 阶段 | 目标和实际变化 | 实测 | 尚待解决 |
|---|---|---|---|
| V0 | 从一个镜面一次折返到纸景，核对展开坐标 | `python spike.py`，两种算法均得 (0.5,0.5)。[原始输出](evidence/v0.txt) | 完整三面镜及透片遮挡 |
| V1 | 完成三幕布景、分层制版、每像素地图和镜面行程表 | 六项测试通过，含等腰直角镜筒的 400 条展开对照、透明遮挡和低分辨率双次逐字节重印。[测试记录](evidence/v1-tests.txt) | 独立观看和镜室反例复核 |
