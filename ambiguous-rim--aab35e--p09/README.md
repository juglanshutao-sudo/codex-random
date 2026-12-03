# 候潮杯 · Tidal Rim

三件能从相对两岸直接观察的纸雕。涨潮时是裂岸浅汊与一面初帆，满潮时是圆礁深潭与双折叶帆，退潮时是窄潮沟与一艘低伏的卷叶舟。每一对投影共用一圈实际口缘。

![涨潮纸雕的计算绘图](images/rising-study.svg)

## 观测

直接打开 [index.html](index.html)，或在此目录运行 `python -m http.server 8000`，访问 `http://localhost:8000/`。交互与下载均可离线使用。选择下方潮景，拖动模型或使用方位滑杆转动纸雕。右侧两幅剪影分别将相机对准 A 岸和 B 岸。

“投影”叠加虚线的正交目标与相距 650 mm 的针孔成像实线。“展开”中，0% 是平放纸带，100% 恢复底边全部折角。眼位偏差图可分别切换两岸、左右和上下偏角。形状取自同一组折面几何，底缘及上缘共享侧壁。

## 打印与装配

| 潮景 | 横向 A4 纸样 | 双面投影与偏角 | 具有展开 UV 的毫米网格 |
| --- | --- | --- | --- |
| 涨潮 · 裂岸浅汊 | [PDF](patterns/rising.pdf) / [SVG](patterns/rising.svg) | [观测图](images/rising-survey.svg) | [OBJ](meshes/rising.obj) |
| 满潮 · 圆礁深潭 | [PDF](patterns/full.pdf) / [SVG](patterns/full.svg) | [观测图](images/full-survey.svg) | [OBJ](meshes/full.obj) |
| 退潮 · 细颈潮沟 | [PDF](patterns/ebbing.pdf) / [SVG](patterns/ebbing.svg) | [观测图](images/ebbing-survey.svg) | [OBJ](meshes/ebbing.obj) |

1. 使用约 0.16 mm 的纸。每件独占一张横向 A4，选择“实际大小”或 100%，用直尺检查 50 mm 标尺。
2. 沿实线剪外缘、底舌、接缝舌片和长方形底座，保留底座内侧的定位曲线。沿带上的短虚线轻压折痕。相邻共面小格可保持平直。
3. 从纸带右端的 1 号开始，编号由右向左增加。印字朝外，左端窄舌片的印色面涂胶，粘到右端首面的空白背面。沿各底舌根部的小虚线向内折 90°，印色面朝下，逐片对齐底座的浅色定位块，把带的底边中线对齐底座曲线。先对齐 1、8、15，再依次固定余下标号。
4. 以底座中心为量距起点，朝 A 岸边中点向外量 551 mm，眼睛离桌面约 367 mm，单眼对准底座中心上方 23 mm。绕到对面以同法观看 B 岸。镜子可选。

PDF 与 SVG 的图形共用毫米坐标。两种格式均已生成并附在目录内。每页自带观察方向、底座、粘接编号、胶舌与校准尺。绘制纸厚中线时采用薄纸设计假设，纸张弯曲半径与胶层厚度没有显式补偿。

## 几何

以 A 岸画面的向右为世界 x，以底座中心为原点，远离 A 岸为 +y，桌面向上为 +z。眼位仰角为 θ=32°，基准高度 h=23 mm。在同一个 x，A 岸上分支对应 B 岸画面 −x 处的下分支，另一支交换上下。两岸本来面对相反方向，B 岸必须横向反转。

令 a、b 为这一对投影的目标竖坐标。正交观测给出 a=(z−h)cos θ+y sin θ、b=(z−h)cos θ−y sin θ。因此 y=(a−b)/(2 sin θ)，z=h+(a+b)/(2 cos θ)。相邻底缘点之间的水平弦长就是相应侧壁展开后的宽度。所有折面保持竖直母线，顶部按同一个横坐标配对。每件有 56 面，接缝在各自的固定编号起点。

有限距离扫描用三维针孔相机，按 ±12° 内每 1° 一点分别改变方位或仰角，对所有对应顶点取投影与理想轮廓的最大距离。阈值为 2 mm。在离散采样上，三件的 A 岸左右容差分别为 −5°～+5°、−5°～+4°、−5°～+5°。详细两岸与两轴结果在 [数值记录](evidence/geometry.json)。

## 复跑

```sh
node scripts/v0-spike.js
node scripts/verify.js
node scripts/generate.js
python -m pip install playwright
python scripts/browser_check.py --out /tmp/tidal-rim-evidence
```

无构建步骤。Node.js 18+ 运行前三条，最后一条使用本机 Chrome/Chromium 或 Playwright 管理的 Chromium。可用 `CHROME_BIN` 指定 Chrome。系统有 Poppler 时还会光栅化交付的 PDF。浏览器脚本在真实的子目录 URL 操作每景、双岸、投影、折叠、键盘、拖拽与下载，捕获桌面、小屏、投影、展开及打印页，并核对一页 A4 打印 PDF。

[设计与验证记录](docs/design.md) · [原始 brief](docs/brief.json)

纸样与效果图均由本项目的轮廓数据生成。已完成数字几何、导出和事件逻辑验证。最终桌面、手机和三份纸样的打印截图已保存至 [evidence/v3](evidence/v3/)。尚未打印试装，成品的折痕精度、粘缝、纸张受潮、辨形率与双眼视差均未做实物验证。

[装配方向复核 V2](docs/assembly-v2.md) · [底舌与定位规复核 V3](docs/assembly-v3.md)
