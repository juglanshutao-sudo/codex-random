# 焦散光谱册 · Catacaustic Folios

三幅以反射光为原料的数码印版。第一幅把半圆镜的尖点翻到斜上方，第二幅用一颗偏心光源在曲镜内牵出双折线，第三幅把同一束光的三个时刻套印成紫色薄膜。

![三幅印版的缩览](evidence/triptych.jpg)

[近日电点 · I](editions/01-perihelion.png) · [缝线 · II](editions/02-suture.png) · [残像 · III](editions/03-afterimage.png) · **[播放《缝线》，四秒循环](editions/02-suture.webp)**

## 运行和改版

Python 3.11+、NumPy 和带 WebP 动画支持的 Pillow。已安装依赖时可完全离线运行。可在空目录建立虚拟环境，进入本项目根目录执行以下命令。

```sh
python -m pip install -r requirements.txt
python folio.py recipes/01-perihelion.json out/first.png
python folio.py recipes/02-suture.json out/cycle.webp --width 460 --frames 48 --fps 12
python folio.py recipes/02-suture.json out/high-angle.png --phase 0.25
python probe.py
python caption_check.py
python collision_check.py --sheet out/comparison.jpg
python verify.py
```

要比较镜面形状，复制第一份 JSON，把 `mirror.modes` 从 `[]` 改为 `[[2, 0.14, 30]]`，输出到新文件，再只改 `source.angle`。角度按几何坐标逆时针计。配方和命令共同决定输出。复用相同文件名会在成功后替换旧图。PNG 为 RGB 图片，默认宽 960 像素；可用 `--width 2400` 导出大图。WebP 在支持动画的浏览器或图像查看器中循环播放。

| 配方字段 | 意义 |
| --- | --- |
| mirror.axes / modes | 水平和竖直比例；每组谐波为阶数、相对振幅、相位角度。振幅绝对值之和须小于 0.95。 |
| mirror.aperture | 开口两端的参数角度，允许跨越 0°，跨度 0.1–360°。 |
| source.kind / angle / radius | parallel 的角度是入射传播方向；point 的角度是发光点相对原点的方位，半径用镜面坐标表示。 |
| source.swing / shutter | 光源动画摆幅；三张套色版从中心光源角度上下各偏移半个 shutter 角。 |
| reach / view | 单次反射的最长可见路程；取景依次是中心 x、中心 y、横跨距离、画面旋角。 |
| stop_at_mirror | true 时反射光在下一次碰到实际开口内的镜面时截止；false 时可继续叠印到最大路程。旧配方缺省为 false。 |
| seed / inks / base | 狭缝式透射纹理及纸底颗粒的种子；依次叠印的三色以及底色。 |

## 模型与作品边界

镜面点为椭圆缩放后的极坐标谐波曲线。切线由解析导数给出，单位法线取切线的垂线。按传播方向计算反射向量，然后求相邻反射半射线的交点。平行、反向、超出曝光路程、光源与镜面重合的交点被剔除。反射线按路程采样，经过固定狭缝透射权重和双线性像素积累，最后加印包络。动态帧从变动的光源角度逐张重新求解。

发行版将单次反射后的轨迹记录到下次碰镜处。求交用含全部光线起点的两倍密度镜面折线，开口两端之间不会凭空连边。入射照明直接指定到整个开口，尚未计算光源到首个落点之间的自遮挡，也未在第二个落点发出新光线。页脚方位盘标示世界坐标中的光源角。亮度是套色曝光量，单位为任意值。印版标题优先使用本机 DejaVu 系列；缺少时 Pillow 使用其自带字体，字形会改变。配方中的英文标题和题诗为单行。

[创作笔记与参考](docs/studio.md) · [V0 数值原始结果](evidence/v0-probe.json) · [V2 标题回归](evidence/v2-captions.json) · [V3 导出与解码](evidence/v3-verify.json) · [同一照明的二次碰镜前后对照](evidence/second-hit.jpg)

本项目代码和配方以 MIT 许可发布，原创印版和动画以 CC BY 4.0 发布，署名为 Catacaustic Folios。未收入第三方图像或字体。参照作品权利归各自所有方。

## 独立验收

复验源码为 `c05508111d79`，项目树为 `d07800a0c9c3`。独立评审的运行条件、原始发现及关闭依据见[评审档案](../_lab/batches/20261201-deda2bae/reviews/P12/)。
