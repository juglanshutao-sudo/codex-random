# 纸上日蚀 · Paper Eclipse

把一帧帧剪纸姿势印到同一张开槽动画盘上，再从盘面取出镜子里应见的动作。原创示例 **Moth Chase** 里，一只红狐狸跃向一只金色飞蛾。十二帧的身体升降和前后腿相位不同，鼻尖和尾巴可用来核对左右方向。

[可打印的 A4 PDF](examples/disc.pdf) · [可播放的 GIF](examples/mirror.gif) · [可编辑的原谱](examples/moth-chase.json) · [矢量动画 SVG](examples/mirror.svg) · [印刷 SVG](examples/disc.svg)

![Moth Chase 的镜中观看样片](examples/mirror.gif)

## 在本机创作

从本目录启动本地服务，在浏览器打开 http://127.0.0.1:8012/ 。编辑器使用本目录的静态文件，无需构建。

```sh
python -m http.server 8012 --bind 127.0.0.1
```

1. 从示例开始，或点「新建」得到六个空白姿势。「＋ 色块」新增三角形剪纸，点色样换色。「＋ 顶点」在当前顶点与下一顶点之间插点。
2. 点击角色或用色块菜单选中图形，拖动圆点调整轮廓。绘图板聚焦后，[ 和 ] 切换顶点，方向键移动一个坐标单位，Shift 加方向键移动五个单位。
3. 点「复制当前帧」得到下一姿势，再移动其顶点。作品可以有 6 至 16 帧，每帧最多 32 个色块。帧率可调为 1 至 18 fps。切到「镜中」后可手动选帧，或播放循环。
4. 为作品命名，点「保存作品」下载 JSON。用「打开作品」重新编辑，浏览器也会尽力保存一份本机草稿。两项导出会分别下载静态 A4 SVG 和可在浏览器中独立播放的镜中 SVG。

## 印制、观看与复算

按实际大小打印 PDF 或 SVG，先用直尺核对 50 mm 标尺。正确时外圆直径为 174 mm。贴在不透光的挺纸上，剪下圆盘，挖空所有 1.5 × 10 mm 白色槽，中心为 3 mm 轴孔。将图面朝镜，使盘可自由转动。从背面观察，顺时针转，透过最上方经过眼前的槽看镜中的动作。槽宽、采光、转轴与镜子距离会影响实物效果。本项目实测覆盖文件、光栅采样与浏览器交互，尚未打印或装配实物。

从自己的 JSON 生成出版物，Node.js 使用内置模块。第二行另需 Python 3、Pillow、Inkscape 和 Poppler 的 pdftoppm。它将实际输出的 PDF 栅格化后制作 GIF。

```sh
node export.js examples/moth-chase.json /tmp/moth-edition
python render_edition.py /tmp/moth-edition
```

第一行写入 disc.svg、mirror.svg、sampling.json；第二行写入 disc.pdf、mirror.gif。生成器会替换指定目录中的同名输出，请给每一版使用独立目录。镜中 SVG 适合现代浏览器，GIF 适合普通图片查看器。

## 从一张盘还原一帧

以盘心为纸面原点，向右、向下为正。画格中心位于半径 60 mm，槽中点位于 79 mm。第 i 格先水平镜像，再绕盘心顺时针旋转 i × 360°/N。图面逆时针转同一角度时，两者抵消。观看窗从印刷盘取样，施加镜面翻转，得到作者绘制的姿势。姿势框大小随格数变化，保证其底角均处于该扇区内。

槽的切向半宽为 0.75 mm。相对最近槽中点的角差为 δ 时，采样点在槽坐标系的位置为 (79 sin δ, 79 cos δ)，横向绝对值不超过 0.75 且径向位于 74 至 84 mm 才开门。样片取每次开门的中心瞬间并保持到下一帧，便于停格校核。曝光积分、视差、暗场闪烁和纸轴偏心均在模型范围之外。[逐半格的开闭与转角表](examples/sampling.json)

## 实测与设计

```sh
python tests/spike.py
node tests/geometry.js
python tests/verify.py
# 选装 Python playwright，并确认 /usr/bin/chromium 存在
python tests/browser.py
```

- V0 的 99 个不对称点恢复误差最大为 1.46 × 10⁻¹⁴ mm。
- V1 覆盖 6 至 16 格，实测 374 个几何及槽边缘算例。独立读取 PDF 所得 GIF，用另一套多边形栅格绘制器比较每个原始姿势，12/12 帧最接近自身，正确帧最大平均绝对色差为 2.119/255，错误镜像最小色差为 21.514/255。
- 浏览器实测包含编辑、下载、重新载入、损坏文件恢复、实际导出和触屏拖动。已打开检查 1280 × 900 与 390 × 844 截图，并修正了手机文件按钮换行和镜中裁切窗。

[需求、参照与四种设计取舍](DESIGN.md) · [V0 输出](evidence/v0.txt) · [V1 几何与印刷输出](evidence/v1.txt) · [浏览器输出](evidence/browser.txt) · [桌面](evidence/desktop.png) · [手机](evidence/mobile.png) · [改色后的镜中帧](evidence/edited-mirror.png)

角色、色块和版面均为本项目原创。前端无外部图片、音频或第三方包依赖。

### V2 印刷净空

6 至 16 格的姿势框均预留至少 0.5 mm 径向净空，包含纸框角点、界环线宽及槽边线宽。运行 `python tests/clearance.py` 可逐盘比较浏览器画面和实际 PDF/GIF 的空白及贴边色块。[逐盘数据](evidence/v2.txt)

### V3 前后帧套描

将画板停在第一帧，按「前 12」把末帧的青色实线叠上来，再按「后 02」显示下一帧的紫色虚线。拖动顶点可比较三帧轮廓的位置，浓度滑块适用于深浅不同的色块。画板边的 ‹ 与 › 可循环换帧，窄屏也能就地检查接缝。按钮上的数字随当前帧及作品帧数更新。套描只属于编辑视图，按原稿导出的盘面和样片可用于对照。

运行 `python tests/onion.py`，可验证首尾连接、辅助轮廓顶点、键盘和触屏操作，并逐字节比较开关套描前后的 JSON 和两种 SVG。[校核记录](evidence/v3.txt) · [桌面套描](evidence/v3-onion-desktop.png) · [手机套描](evidence/v3-onion-mobile.png)

## 独立验收与本批展示

[已审源码、发现与复验](REVIEW.md) · [批次交付记录](../_lab/batches/20261202-d79ca99cb0/DELIVERY.md) · [作品展览](../_lab/batches/20261202-d79ca99cb0/index.html)
