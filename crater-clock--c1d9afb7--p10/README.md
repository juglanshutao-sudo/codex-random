# Crater Clock · 陨坑时钟

在圆盘上落下一枚撞击，再把灯转到另一侧，就能读出旧坑被新坑压过的地方。Crater Clock 是一台生成合成地形的浏览器版画台。铁红《Ferric Nocturne》、蓝灰《Blue Recess》和铜绿《Verdigris Drift》共用一套版式，各有自己的种子、光线和可修改的底稿。

![落印、改龄期并转光之后的桌面工作台](evidence/v1/desktop.png)

## 启动与操作

项目无需安装运行库。从此目录执行 `python -m http.server 8000 --bind 127.0.0.1`，在浏览器打开 `http://127.0.0.1:8000/`。运行时使用浏览器 Canvas 2D 和本地存储，无外部网络资源。

1. 选 Fine、Medium 或 Broad，在圆盘上点按。新撞击会覆盖下方的一部分旧盆地和抛射沉积；选择 **Lift last impact** 可提起末笔。用 Tab 聚焦印面后，可用方向键瞄准，Shift 加快移动，Enter 或空格落印。
2. **Surface age** 同时调低撞击浮雕、削弱新鲜抛射痕、放宽环缘。**Raking light** 改变打光方位，正北为 0°，向东为 90°。印面左侧 A—A′ 曲线来自中央横剖面。
3. 点击系列题名可来回切换，各件作品分别保留。输入非负整数种子并选择 **Rebuild** 可重新编排当前版。它会先询问是否覆盖当前稿件。使用同一种子、相同参数与相同落印顺序可以重现地形。
4. **Save plate** 下载可编辑 JSON，**Open plate** 将其重新打开。稿件记录每次落印的位置、半径、局部龄期和形状种子。浏览器会在当前站点保存最近编辑的三件稿件，换设备时使用 JSON。
5. 在 **Output** 中选择 **Relief print** 或 **Height map**，再点击 **Export**。前者导出带题名和参数的 1200 × 750 PNG；后者为 680 × 680 线性灰度 PNG，圆外透明，零面编码为 128，换算公式为 `gray = clamp(128 + 1800 × h, 0, 255)`。高度采用画面直径的无量纲比例。两种导出均不包含界面控件。

项目提供可直接打开的[编辑稿](evidence/v1/composition.json)、[成品版画](evidence/v1/print.png)与[对应高度图](evidence/v1/height.png)。

## 模型与适用范围

每件母版由 8 个构图主坑和 159 个次级撞击形成。一幅平面浮点场保存顺序覆盖后的基岩高程。每次撞击在凹盆中将旧表面的一部分向局部坑底混合，再叠加新盆地、环缘及抛射痕。覆盖使顺序不可交换；龄期决定痕迹幅度、缘宽和粉尘对比。斜光使用中心差分坡度和合成圆盘照明，纸张颗粒在固定种子下可复现。高度图只编码基岩，照明形成的整体圆盘明暗位于着色层。

这是一组原创合成艺术。龄期为创作参数，不对应地质年份。单版最多 400 次撞击。为保证可移植的灰度 PNG 输出，超过编码区间的高度会截在黑端或白端；JSON 保留计算所需的完整事件数据。跨浏览器字体回退和文字栅格化可能使题签像素不同。

## 核验与来源

- 核心模型试验可运行 `node tests/model.cjs`。[V0 原始数值](evidence/v0-model.json)
- 端到端脚本依赖 Python、Playwright、Pillow 和 Chromium，默认使用 `/usr/bin/chromium`，可设置环境变量 `CHROMIUM`。运行 `python tests/flow.py /tmp/crater-verification` 即可在临时本地服务中重走真实下载与重开。脚本比较重印 PNG 的 SHA-256，并验证坏档恢复、键盘和触屏。[V1 原始报告](evidence/v1/flow.json)
- 截图在真实浏览器内操作后采集，手机条件为触屏仿真。[桌面](evidence/v1/desktop.png) · [窄屏全页](evidence/v1/mobile.png) · [窄屏首屏](evidence/v1/mobile-viewport.png)
- [四种设计方向与三项已查阅参考](docs/design.md) · [阶段记录](docs/iterations.md) · [原创代码与图像的 MIT 许可](LICENSE)

作品使用系统字体，未打包第三方图片、字体或运行时代码。
