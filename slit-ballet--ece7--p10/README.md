# 狭缝舞谱 · 折光衣

舞者从一条固定的竖线前走过。朱红衣翼先合拢，青金衣翼随后打开。同一条狭缝在不同时间看到不同颜色，观众可以沿成品的横轴读出这段独舞。第二张作品让狭缝随手臂倾斜，第三张在舞者停住的一瞬横移狭缝，从衣褶里取出一段静止的时间。

![三联接触印样，左边为舞者与狭缝位置，右边为实际输出](works/contact-print.jpg)

[播放原创舞谱，120 帧，7.2 秒](works/the-pleated-hour.gif) · [门槛](works/threshold/print.png) · [穿针](works/needle/print.png) · [回针](works/return/print.png)

## 自己洗印一张

在本目录运行。需要 Python 3.12、Pillow 和 NumPy。下面的命令读取随附的原始舞蹈，生成一个新目录。目录中有无文字覆盖的 PNG、逐列的来源表 map.csv 和含扫描谱的 recipe.json。

```sh
python -m pip install -r requirements.txt
python ballet.py scan works/the-pleated-hour.gif examples/needle.json my-print
```

换成自己的素材，只需把第一个参数换成 GIF 或装有 PNG、JPEG 静帧的目录。帧目录按文件名自然排序，pose2 在 pose10 前。所有帧须同尺寸，透明像素合成于黑底。EXIF 方向沿用存储像素，建议预先将摄影素材烘焙为一致方向。默认按解码后的帧序号取样。需要保留停顿长度时可选用下文的实时时钟。输出位置须是上级已存在的新文件或新目录，同名作品会得到保留。

## 改动作，改扫描

[舞蹈谱](examples/dance.json)每行 cues 依次是乐句相位、横向站位、左翼抬升、右翼抬升、转身幅度和屈膝深度，范围均为 0 到 1。第一拍和末拍姿态相同，段内以缓入缓出连接，最后一张停在末拍之前，循环时自然进入下一拍。每个翼面由分格褶片、边饰和随相位变化的弯折组成。把 0.61 拍的屈膝深度从 0.76 改到 0.1，身体将在这一拍立起。生成自己的新 GIF 后可直接再扫描。

```sh
python ballet.py dance examples/dance.json my-dance.gif
python ballet.py scan my-dance.gif examples/return.json my-return
```

[穿针的扫描谱](examples/needle.json)含成品像素宽度 width 和若干节点 knots。节点的四个数分别是成品横向进度、源帧进度、狭缝顶部横坐标、狭缝底部横坐标，均归一化为 0 至 1。第一项必须从 0 严格递增至 1。其余三项在节点之间线性插值，源帧进度可以增加、停住或倒退。以下扫描覆盖整段原片，先在左半幅倾斜取样，再剪到对角方向。

```json
{"width": 720, "knots": [[0,0,0.2,0.5], [0.5,0.3,0.8,0.2], [1,1,0.35,0.7]]}
```

每个输出列先确定帧号和上下端源列，均取最近整数，半格向大坐标进位。随后在该帧中逐行连接两端，再取整。输出高度等于原始高度；仅一行时采用顶部坐标。map.csv 的帧号、源列和输出列均从零开始；输出保持原片各行上下方向。单张静帧组成的目录也可用于空间取样。成品由原片真实像素组成，GIF 源的离散色阶与连续重复数列会产生版画状梯纹。

## 复现、出处和交付状态

```sh
python -m unittest discover -s tests -v
python tests/verify_editions.py works
python plate.py works my-contact-print.jpg
```

独立于生产算法的检查器以有理数推导三张成品的 2,880 个狭缝位置，并用 Pillow 重开 GIF 与 PNG 对比 1,013,760 个 RGB 像素。接触印样左侧的浅线取自旁边成品实际的一列。海报排印优先使用本机 DejaVu Serif/Sans/Mono，缺失时回退至 Pillow 字体，原始 GIF 和三个洗印作品不依赖字体。

本目录由 P10 负责人 /root/p10 实现。作者的初版与后续独立复验分别记录在迭代与审查材料中。[立项与实际阅读的三个参照](REFERENCES.md) · [迭代与验证记录](evidence/iterations.md) · [可复核输出](evidence/v1.txt)

舞谱、程序、源舞蹈、三条扫描路径、成片、海报和坐标夹具均为本项目原创。Pillow 使用 HPND 许可，NumPy 使用 BSD-3-Clause 许可，DejaVu 字体含 Bitstream Vera 派生许可；本目录只提供依赖清单，不打包第三方库、字体和参照作品图像。

### 用实际曝光时间洗印与复核

扫描配方使用 `"time_unit":"elapsed_ms"` 时，读取 GIF 各帧延迟。静态帧序列可给出顺序相同的正整数 durations_ms 数组。时间边界属于下一帧，终点属于最后一帧，支持正扫、倒扫和定格。默认设置按帧号进行，沿用原作的视觉节奏。运行 `python ballet.py verify examples/hold.gif works/hold` 可重放 100/800/100 毫秒的三色样片。11 个采样列分别落在三帧的数量为 1、8、2。verify 同时检查源帧身份、导出列坐标及 PNG。[演示配方与时间记录](works/hold/recipe.json)

旧版回执支持帧号时钟，核对源尺寸、帧数、扫描参数及重放的坐标表和 PNG。该版回执缺少源帧指纹，未被采样的源像素身份只能使用新版回执核验。

[独立审查、受审版本与复现记录](REVIEW.md)
