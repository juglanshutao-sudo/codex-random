# Crater Clock · 陨坑时钟

在圆盘上落下一枚撞击，再把灯转到另一侧，就能读出旧坑被新坑压过的地方。Crater Clock 是一台生成合成地形的浏览器版画台。铁红《Ferric Nocturne》、蓝灰《Blue Recess》和铜绿《Verdigris Drift》共用一套版式，各有自己的种子、光线和可修改的底稿。

![从台面逐一导出的《Ferric Nocturne》《Blue Recess》《Verdigris Drift》三联版](evidence/v3/series.jpg)

## 启动与操作

项目无需安装运行库。从此目录执行 `python -m http.server 8000 --bind 127.0.0.1`，在浏览器打开 `http://127.0.0.1:8000/`。运行时使用浏览器 Canvas 2D 和本地存储，无外部网络资源。

1. 选 Fine、Medium 或 Broad，在圆盘上点按。新的编号定位环会标出本次落点。在旧坑边缘再印一次，点击 **Compare last** 可以逐像素切换末笔前后，再选 **Lift last impact** 可提起末笔。定位环、瞄准圈均位于成品图层之外。用 Tab 聚焦印面后，可用方向键瞄准，Shift 加快移动，Enter 或空格落印。
2. **Surface age** 同时调低撞击浮雕、削弱新鲜抛射痕、放宽环缘。**Raking light** 改变打光方位，正北为 0°，向东为 90°。印面左侧 A—A′ 曲线来自中央横剖面。手机首屏即可调光。点按 **Plate key** 可在图外阅读题名、种子、龄期、方位和放大的剖面曲线。
3. 点击系列题名可来回切换，各件作品分别保留。输入非负整数种子并选择 **Rebuild** 可重新编排当前版。它会先询问是否覆盖当前稿件。使用同一种子、相同参数与相同落印顺序可以重现地形。
4. **Save plate** 下载可编辑 JSON，**Open plate** 将其重新打开。稿件记录每次落印的位置、半径、局部龄期和形状种子。浏览器会在当前站点保存最近编辑的三件稿件，换设备时使用 JSON。
5. 在 **Output** 选择制版用途后点击 **Export**。查看末笔前后对照时，导出会回到完整稿并输出最新的全部撞击。

| 输出 | 格式和用途 |
| --- | --- |
| Relief print | 1200 × 750 彩色 PNG，含题签、剖面、种子、龄期和灯向，可直接作为作品保存。 |
| Height map | 680 × 680 的 8 位灰度预览。零面编码为 128，灰度公式为 `clamp(128 + 1800 × h, 0, 255)`。圆盘外透明。 |
| Terrain master | 680 × 680 单通道 16 位 PNG。保留本版全部高程范围，适合继续重新打光或用于位移贴图。0 表示圆外透明，1 到 65535 对应本版最低和最高浮雕。文件内嵌标定。 |

可直接取用[逐笔编辑稿](evidence/v1/composition.json)、[对应版画](evidence/v1/print.png)、[8 位高度预览](evidence/v1/height.png)与[16 位地形母版](evidence/v3/terrain-16.png)。

### 从地形母版还原高度

PNG 的 `HeightMin`、`HeightMax`、`HeightStep` 和 `HeightUnits` 文本块给出本版标定。按原始整数读取像素，排除 0，再计算 `h = HeightMin + (sample - 1) × HeightStep`。高度单位为圆盘直径的比例。不同版的高程范围可以不同，跨版比较前应先还原高度。将文件用作纹理时选线性 / Non-Color，读取原始样本。下面的 Python / Pillow 片段读取圆盘中心高度。

```python
from PIL import Image

im = Image.open("evidence/v3/terrain-16.png")
sample = im.getpixel((im.width // 2, im.height // 2))
if sample:
    h = float(im.info["HeightMin"]) + (sample - 1) * float(im.info["HeightStep"])
    print(h, im.info["HeightUnits"])
```

## 模型与适用范围

每件母版由 8 个构图主坑和 159 个次级撞击形成。一幅平面浮点场保存顺序覆盖后的基岩高程。每次撞击在凹盆中将旧表面的一部分向局部坑底混合，再叠加新盆地、环缘及抛射痕。覆盖使顺序不可交换；龄期决定痕迹幅度、缘宽和粉尘对比。斜光使用中心差分坡度和合成圆盘照明，纸张颗粒在固定种子下可复现。高度图只编码基岩，照明形成的整体圆盘明暗位于着色层。

这是一组原创合成艺术。龄期为创作参数，不对应地质年份。单版最多 400 次撞击。8 位预览会截断超出其固定编码范围的高度。16 位母版按该版完整高程重新量化，最大舍入误差为半个标定步长。JSON 保留重算所需的完整事件数据。跨浏览器字体回退和文字栅格化可能使题签像素不同。

## 核验与来源

- 核心模型试验可运行 `node tests/model.cjs`。[V0 原始数值](evidence/v0-model.json)
- 端到端脚本依赖 Python、Playwright、Pillow 和 Chromium，默认使用 `/usr/bin/chromium`，可设置环境变量 `CHROMIUM`。运行 `python tests/flow.py /tmp/crater-verification` 即可在临时本地服务中重走真实下载与重开。脚本比较重印 PNG 的 SHA-256，并验证坏档恢复、键盘和触屏。[V1 原始报告](evidence/v1/flow.json)
- `python tests/review_flow.py /tmp/crater-overprint` 检查重叠落点、无损对照与撤回、触屏灯向、键盘瞄准和剖面文字。[V2 原始报告](evidence/v2/review-flow.json)
- `python tests/precision.py /tmp/crater-master` 另需 NumPy。它通过浏览器实际导出 16 位 PNG，用 Pillow 解码，并与 Node 重算的 362,072 个有效高程单元逐点对照。示例稿占用 46,377 个灰度编码，最大绝对误差为 0.000000431 个圆盘直径。[V3 数值与极端叠印反例](evidence/v3/precision.json)
- 截图在真实浏览器内操作后采集，移动条件为触屏仿真。[叠印后的桌面](evidence/v2/desktop.png) · [手机落点与光照首屏](evidence/v2/mobile-viewport.png) · [蓝灰版的母版导出](evidence/v3/desktop-master.png) · [手机剖面与导出选项](evidence/v3/mobile-master.png)
- [四种设计方向与三项已查阅参考](docs/design.md) · [阶段记录](docs/iterations.md) · [原创代码与图像的 MIT 许可](LICENSE)

作品使用系统字体，未打包第三方图片、字体或运行时代码。

[独立审查、版本与复验结果](REVIEW.md)
