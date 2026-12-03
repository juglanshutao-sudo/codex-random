# 夜班的圆 · The Round Shift

56 秒原创无对白动画，960 × 540，24 帧/秒。洗衣房的滚筒把一个转动交给门卫，门卫把它交给早餐摊，摊主又把它交给首班车。走完整条街要到最后一镜。

[播放或下载完整影片（MP4）](output/the-round-shift.mp4) · [查看放映接触表](evidence/v1/playback-contacts.jpg) · [逐段分镜与时码](inputs/storyboard.csv)

![沿街四人和停靠的首班车](evidence/v1/last-frame.png)

## 观看

下载 MP4 即可用浏览器或系统播放器打开。开声能听到滚筒、门岗、蒸汽与首班车的声音。影片有原创环境声和短促的提示音，全片无台词。建议第一次连续播放，看完再逐帧看剪辑。

| 接点 | 圆形动作交接 | 解码帧 |
|---|---|---|
| 12.000 秒 | 滚筒玻璃 → 手电反光镜 | [286 至 289 帧](evidence/v1/cut-1.jpg) |
| 25.000 秒 | 手电反光镜 → 摊主手中锅盖 | [598 至 601 帧](evidence/v1/cut-2.jpg) |
| 38.000 秒 | 锅盖 → 首班车前轮 | [910 至 913 帧](evidence/v1/cut-3.jpg) |

## 重新制作

在本项目根目录运行。使用 Python 3、NumPy、Pillow、系统的 librsvg 2、Cairo、Noto CJK 字体和带 libx264/AAC 的 FFmpeg。浏览器复播脚本另需 Playwright 的 Python 包、系统 Chromium 和可用的本机 7412 端口。制作、验证及观看均可离线完成。

```sh
python3 src/probe.py
python3 src/film.py
python3 src/verify.py
python3 src/playback.py
```

导出指定时刻的原画，例如 `python3 src/film.py --still 29.8 --output output/breakfast.png`。时间必须在 0 至 56 秒之间，不含片尾边界。编码约需数分钟。数字测量采用成片 RGB 像素，重做该项不需要 Chromium。

[原始分镜草图](inputs/boards.svg) · [镜头关键帧](inputs/score.json) · [运动曲线](src/motion.py) · [人物与场景矢量原画](src/drawing.py) · [声音与编码](src/film.py)

## 如何复算

镜头表中的关键帧依次给出绝对秒、圆心 x、圆心 y、名义半径及三者的一阶速度。像素原点位于画面左上。青色窄线是器物的边圈，画在名义半径的 95.6%。橙红的单向油漆痕帮助辨认轮缘转过的角度。画面中所有角度以向右为零、顺时针为正。

`src/verify.py` 先核对完整视频和音频，再独立解码每刀前后各四帧。在分镜提供的宽搜索区域内根据颜料颜色选点，拟合圆周，并计算色痕重心的方位。以跨刀一步和同侧六步平均值的差为残差。每一项位置或半径残差应小于 0.8 像素，角度残差小于 1°。圈外 RGB 平均绝对差大于 12/255 才判作环境跳切。

[逐帧原始像素测量](evidence/v1/cut-pixels.csv) · [三处接点残差](evidence/v1/transitions.json) · [完整解码流信息](evidence/v1/decoded-streams.json) · [正常速度播放日志](evidence/v1/playback.json) · [连续放映与复核记录](docs/放映记录.md)

## 轮次

- **V0** 检查三次交接的理想运动曲线，并在每刀加入 25° 的反例。输出含每一项的原始四帧数据。[数值与反例](evidence/v0/probe.json) · [动作草图](evidence/v0/contact.png)
- **V1** 补齐四个工种、街道纵深、合成声轨及最后拉远。样片检查后重新遮挡摊主腰部，把公交改为沿路缘驶入停靠，让灯杯棱面与锅盖压纹随轮缘记号转动。当前版本交由独立评审，重点为手电转至锅盖时的动作可读性和终镜人物辨识。[制作承诺与构图取舍](docs/制作承诺.md) · [三项参照](docs/参照.md)
