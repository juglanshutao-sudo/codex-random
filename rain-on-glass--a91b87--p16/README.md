# 玻璃雨记 · The Last Crossing

隔着信号楼对岸的一扇窗，看最后一班电车从高架桥上驶过。第一阵雨落下时，远处钟面清晰可辨。车窗亮起来，焦点移到近处的玻璃。列车穿过暴雨后，钟楼重新清晰，水痕仍留在原处。

[播放成片（MP4，10.5 秒，含原创立体声）](output/the-last-crossing.mp4) · [查看从成片解码的六格分镜](output/contact-sheet.jpg)

![三个镜头各取两帧](output/contact-sheet.jpg)

## 放映与重渲染

普通 MP4 播放器可直接放映成片。创作者可用指定的降雨种子重新获取任意无损帧、改动场景、重新配音或核对一次汇流发生前后的质量。以下命令从本目录执行。

```sh
python -B film.py frame 156 /tmp/storm.png
python -B film.py frame 156 /tmp/other-storm.png --seed 94
python -B film.py movie /tmp/crossing.mp4 --seed 6819 --ledger /tmp/water.json
python -B film.py board /tmp/crossing.mp4 /tmp/board.jpg
python -B -m unittest -v
python -B verify.py /tmp/crossing.mp4 --seed 6819
```

依赖为 Python 3.10+、NumPy、Pillow 10.1+（含 FreeType），并需在 PATH 中提供配有 libx264 和 AAC 编码器的 FFmpeg 及 ffprobe。单帧输出无需 FFmpeg。作者实测 Linux，Python 3.12.14，NumPy 2.3.5，Pillow 13.0.0，FFmpeg 7.1.5。种子接受整数，帧号 0–251。单帧命令从第 0 帧演算至目标帧，无需预先制作视频。成片输出前先在目标目录的临时子目录编码，成功后替换目标文件。

## 分镜与声场

| 时间 / 帧 | 镜头与动作 | 声音 |
|---|---|---|
| 0.00–3.00 秒 / 0–71 | First light。宽景中，系泊小船与钟楼隔水相望，第一节车厢从画面左侧进入。零星水珠停在窗上。 | 每次新雨滴的落点决定左右声像，较大的雨滴音高较低。 |
| 3.00–7.25 秒 / 72–173 | The crossing。剪入较紧的构图，远景失焦，列车穿过钟楼前的桥面。雨珠相碰、向下游走，能从弯曲的轨迹追到下端的水珠。 | 高频雨声升起，底层的低频列车声渐近，一对信号钟音跨越切镜。 |
| 7.25–10.50 秒 / 174–251 | Still water。镜头拉开。雨源关闭，仍在滑动的水珠继续流失或重新停住，车尾驶出桥面。 | 新雨滴的敲击声止息，钟音与列车低频衰减至片尾。 |

## 改画面与水滴

- 在 [scenery.py](scenery.py) 编辑三组色彩、码头建筑、吊机、信号钟楼、拱桥和渡船。河面倒影从这一原创天际线逐行翻折和剪切取得。列车按同一时间轴独立绘制。远处河面的波纹为固定绘景。
- 在 [rain.py](rain.py) 调节每段沉积速率、合并接触距离、脱钉阈值及滑行速度。一滴的半径与质量的立方根成正比。接触时合并质量，并按质量加权合并位置和速度。每个模拟刻按固定顺序处理接触，连锁合并可能延至下一刻。
- 脱钉门槛随位置和局部湿润程度变化；滑动的水滴使用较低的停住门槛。每次滑动把液体沉积到经过的网格上。剩余液膜缓慢蒸发；流出画幅的液体计入排水。每一帧分别核对雨源总量、活滴、液膜、排水和蒸发。首帧前的 29 粒旧水珠也计入总量。
- 在 [film.py](film.py) 编辑景深、折射取样、玻璃边缘和立体声合成。每滴水珠取一块倒置、缩小的码头图像，两侧边缘折暗并接取窗面高光。水迹场参与局部清晰度和边光计算。种子控制雨滴与敲击声，码头绘景有独立固定种子。

## 作者实测

默认种子 6819 产生 373 次新落滴、143 次合并与 88 次脱钉。第 173 帧有 31 粒水珠在移动，片末剩余 187 粒，均已停住。片末水源总量 906.3962，活滴 225.0647、液膜 145.9339、排水 461.6678、蒸发 73.7298，单位均为模型质量。252 帧最大守恒残差约 5.15 × 10⁻¹³。[逐帧账本](evidence/ledger.json) · [最初核心探针](evidence/v0.txt)

[测试](test_rain.py) 实跑合并前后体积与动量、跨桶碰并、钉住及脱钉、液膜、复现、变化种子和逐帧守恒。测验共 4 个。两次重渲第 156 帧 PNG 的 SHA-256 均为 `1ce3b78e28d1686071ebf517ccfc764967b83ac12a4684ec3fccafad025b845e`；种子 94 得到 `8360a35847274f7016de63bc9fefc6ec9c31f12e769282fad867f810c3f6386e`。帧号 252 返回退出码 2。跨版本编码器、图像库或硬件可能改变图像字节。[运行结果](evidence/tests.txt)

[成片核验](verify.py) 解码全部 252 帧与音轨。12 个抽样帧含两次剪切前后，与种子重算原图的 RGB 平均绝对差为 1.517–2.276 / 255。人眼复查六格分镜及全尺寸第 156 帧，钟楼和列车车灯保持可辨，暴雨镜头的前景水珠和残迹清晰。成片视频和声音均长 10.5 秒，暴雨段音频均方根约为前后两段的三至四倍。[解码记录](evidence/decode.txt)

## 创作依据与来源

1. Kaneda、Kagawa、Yamashita（1993）以不同的静态、动态临界重量控制玻璃上的雨滴起停，并让水流在路径上留下质量。本片实现双阈值、摆动路径和可核查的残留液量；阈值为艺术设定，未标定玻璃倾角或接触角。[Animation of Water Droplets on a Glass Plate](https://home.hiroshima-u.ac.jp/kin/publications/CA93/wdroplet.html)
2. Chen、Chen、Wong（2013）以粒子和高度图描述合并、水迹与残留滴。本片以粒子和二维质量场联系流动与显示。薄膜留在网格上逐渐蒸发；研究中的残滴重建、三维自由表面细节及实时性均超出此实现。[论文与机构摘要](https://ir.lib.nycu.edu.tw/handle/11536/23427)
3. Lucas Bebber 的 RainEffect 着色器分别读取水层方向、厚度与前景纹理，以偏移取样绘制折射。本片使用 CPU 上的局部椭圆透镜、原始风景取样和独立水迹边光。折射属于图像近似，未求解多次光路。[RainEffect 片元着色器](https://github.com/codrops/RainEffect/blob/master/src/shaders/water.frag)

以上页面及源码于 2026-12-01 查阅。本项目的场景、列车、玻璃、雨滴计算、声音、程序及分镜编排均为原创。全片使用程序绘景和声音合成，无外采图像、素材片段或录音。分镜表的字来自 Pillow 自带的 Aileron Regular 子集。运行环境使用 NumPy（BSD-3-Clause）、Pillow（MIT-CMU）、Python（PSF）和系统 FFmpeg（此构建设备启用 GPL / libx264）。仓库仅分发源码及其媒体输出，依赖由运行者安装。[Pillow 字体说明](https://pillow.readthedocs.io/en/stable/reference/ImageFont.html#PIL.ImageFont.load_default) · [FFmpeg 许可证说明](https://ffmpeg.org/legal.html)
