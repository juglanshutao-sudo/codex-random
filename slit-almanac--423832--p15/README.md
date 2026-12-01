# Slit Almanac · 飞鱼夜渡

![A sweep catches the fins of the flying fish, stretching them into a long red and silver arc.](evidence/fold/plate.png)

一群飞鱼在八秒内跃过海面。让画面左边先曝光、右边晚曝光，尾鳍会一路伸展开；让时钟在月亮前折返，鱼头又收拢成形。Slit Almanac 将带实拍时间戳的静帧序列变成时空剖面，适合影像作者和版画实验。附带的 57 张原画完全由本项目的程序绘制。

## 试印

Python 3.12、NumPy 与 Pillow。进入项目目录，在空路径试印。下列版本用于生成仓库中的 PNG。

```sh
python -m pip install -r requirements.txt
python -B almanac.py render examples/fold.json /tmp/my-first-edition
python -B almanac.py init examples/night-passage/frames.csv /tmp/my-sweep.json --field wave --angle 32 --bend 0.26 --cycles 1.5 --knots 0:0,0.6:1,1:0.2
python -B almanac.py render /tmp/my-sweep.json /tmp/my-second-edition
python -B -m unittest discover -v
```

每一版包含透明通道的 plate.png、16 位灰度 time-16.png 与带秒数色标的 time-key.png。time-16 的 0 对应第一个时间戳，65535 对应最后一个。JSON 中保留相对原图路径、实际时间、画幅、参数与每一原图的 SHA-256。修改配方再导出到新目录即可对照。读取原图时会重新校验其指纹；需携带原图和配方一起移动。使用相同运行环境和原图重开同一配方可得逐字节相同的三张 PNG。

| 试印 | 图版与用时 |
| --- | --- |
| 折返 | [图版](evidence/fold/plate.png) · [时间地图](evidence/fold/time-key.png) · [配方](examples/fold.json) |
| 涌浪 | [图版](evidence/swell/plate.png) · [时间地图](evidence/swell/time-key.png) · [配方](examples/swell.json) |
| 同心潮 | [图版](evidence/iris/plate.png) · [时间地图](evidence/iris/time-key.png) · [配方](examples/iris.json) |

## 自己的帧序列

提供至少两张像素尺寸一致的 RGB、灰度或 RGBA 静态图像，预先按 sRGB 和正确朝向输出。以 UTF-8 CSV 两列索引，时间单位为秒，可从负数或非零值开始，严格递增，可不等距。图像路径相对 CSV 文件，带逗号的文件名按 CSV 规则加引号。每个位置只读动画容器的首帧。

```csv
seconds,path
-0.2,frames/a.png
0.09,frames/b.png
1.5,frames/c.png
```

- sweep 按角度把空间投影到时钟；0° 由左至右，90° 自上而下。wave 沿垂直于该方向的轴起伏，bend 控制波幅，cycles 控制频率。iris 按像素距离从 center 向外展开。
- knots 为位置到相对时刻的分段直线控制点，横坐标从 0 严格增加至 1，纵坐标可停留、倒播或折返。时间取值以真实录制时长归一化。
- size 改变输出尺寸，将指定的整个画幅映射到原始画幅。drift 的两个数以原图像素计，从首帧的负半位移平移至末帧的正半位移，越界采样钳在边缘。
- 内核在相邻时间戳之间插值，时间和空间双线性混合均在预乘透明度的线性光 sRGB 中运算。它逐帧验证文件，仅同时保留相邻两张解码帧。画面内移动的鱼鳞受原片帧率限制，会显露离散的重影。
- 若需复核原画，通过 `python -B flying_fish.py /tmp/flight-frames` 重新生成完整序列。场景、印痕、运动轨迹和色板均见本项目的 [原画程序](flying_fish.py)。

## 参照

实际阅读了以下作者或产品文档。程序、美术及示例均独立制作。

- Golan Levin 的索引比较了连续视频切条与曲面取样。由此设定可倾斜的切面和可改变焦点的圆形时间场，三种实际切场见上表。[An Informal Catalogue of Slit-Scan Video Artworks](https://www.flong.com/archive/texts/lists/slit_scan/)
- Martin Reinhart 的 tx-transform 通过改变观看时空轴的方式让运动改变物体的形状。示例让运动轨迹与扫描线同向或背向相交，展示翅膀的拉长和压缩。项目聚焦于静态切片。[tx-transform](https://www.tx-transform.com/)
- Adobe 的 Time Displacement 文档将明暗值与前后取样的时刻关联。本项目用 16 位绝对区间图和标有实际秒数的色键，让每个输出像素都能回查采样时刻。[After Effects · Time effects](https://helpx.adobe.com/after-effects/desktop/apply-effects-and-animation-presets/list-of-effects/time-effects.html)

负责人 /root/p15。V0 实验与不等距时间尺误差见 [v0.txt](evidence/v0.txt)。用 `python -B -m unittest discover -v` 检查时间、空间、透明度、指纹和配方重放。
