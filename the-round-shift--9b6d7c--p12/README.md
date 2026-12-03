# 夜班的圆 · The Round Shift

洗衣工手边的滚筒转成门卫的手电，手电转成早餐摊的锅盖，锅盖转成首班车的前轮。镜头越过站牌，四个彼此接班的人第一次出现在同一条街上。

**[播放正片（56 秒，有环境声）](output/the-round-shift-v2.mp4)**　**[在手机上看剪辑观察册（24 秒，竖屏）](output/motion-study.mp4)**

![正片终镜，四处工作都在同一条街上](evidence/v2/last-frame.png)

## 看三次交接

正片采用 960 × 540、24 帧/秒。片中的动作、人物、空间、环境声和提示音均为原创。第一次观看可以只看正片。竖屏观察册用三分之一速度同时放映整个镜头和器物局部，末页并列放大同一帧里的四位劳动者。

| 圆形动作交给谁 | 正片时间 | 观察册时间 | 解码后的四帧 |
|---|---|---|---|
| 滚筒玻璃 → 手电反光镜 | 12.000 秒 | 3.000 秒 | [F0286–0289](evidence/v2/cut-1.jpg) |
| 手电反光镜 → 摊主手中的锅盖 | 25.000 秒 | 9.000 秒 | [F0598–0601](evidence/v2/cut-2.jpg) |
| 锅盖 → 首班车前轮 | 38.000 秒 | 15.000 秒 | [F0910–0913](evidence/v2/cut-3.jpg) |

[原始分镜草图](inputs/boards.svg) · [逐段时间码与动作](inputs/storyboard.csv) · [运动关键帧](inputs/score.json) · [三个参照及具体借鉴](docs/参照.md)

## 从项目根目录复跑

制作与像素验证使用 Python 3、NumPy、Pillow、librsvg 2、Cairo、Noto CJK 字体、fontconfig，以及带 libx264/AAC 的 FFmpeg。浏览器复播另需 Python Playwright、系统 Chromium 和本机可用的 7412 端口。已有的 MP4 可以直接离线在系统播放器观看。

**V2 正片和前后对照**

```sh
python3 src/film.py
python3 src/verify.py
python3 src/compare.py
python3 src/playback.py
```

**V3 观察册与来源复核**

```sh
python3 src/study.py
python3 src/verify_study.py
python3 src/playback.py --study
```

第二组命令直接读取随项目交付的 V2 正片及其测量表。随时可用 `python3 src/film.py --still 29.8 --output output/breakfast.png` 导出矢量原画。时间范围为 0 ≤ t < 56 秒。

## 三轮如何改变成品

- **V0** 在三个接点测试圆心、半径、方位与速度，另对每一刀施加 25° 错相验证失败边界。运行 `python3 src/probe.py`。[实验数据和反例](evidence/v0/probe.json) · [动作草图](evidence/v0/contact.png)
- **V1** 完成首版原创电影、四个工作场景和首班车拉远镜头。独立初评发现，在 320 × 180 下，第二刀的锅盖缺少偏心纹理，远景司机的头部也较难辨识。[首版全片](output/the-round-shift.mp4) · [首版放映](docs/放映记录.md) · [独立初评](reviews/arts-v1.md)
- **V2** 锅盖增加随动的月牙压纹和铆点，驾驶窗里重绘更大的帽檐、领巾和方向盘。对同三帧的 320 宽解码图计数，锅盖中环深色压纹从 0、0、0 像素增至 41、44、45；取最后同一扇车窗，暖色像素从 15 增至 35。[并排对照](evidence/v2/before-after.png) · [原始统计](evidence/v2/before-after.json) · [小屏实播](evidence/v2/playback-contacts.jpg)
- **V3** 从 V2 编码后的镜头制作 360 × 640 的剪辑观察册。两种大小的画面同步，片中的方位数取自成片色痕实测。终镜的四张放大图均来自 55.500 秒这一帧。[竖屏实播](evidence/v3/playback-contacts.jpg) · [四处人物放大](evidence/v3/portrait-ending.png) · [576 帧来源表](evidence/v3/frame-map.csv) · [两轮详细记录与边界](docs/小屏修订.md)

## 技术复核

镜头关键帧采用显示像素，依序为时间、圆心 x 与 y、名义半径、x/y/半径的一阶速度。相邻两个镜头用 Hermite 插值共享同一端点和速度。器物边圈位于名义半径的 95.6%，轮缘上的单向漆痕提供顺时针方位。作者在全片解码后重新从 RGB 像素拟合圆周，在每刀前后各量四帧。跨刀运动与同侧六步均值之差小于 0.8 像素、1°，另核对切前和切后两组中位数。圈外 RGB 平均绝对差须大于 12/255。

竖屏验证先核对全部 576 个帧号的映射，再从重新编码后的观察册抽取 20 帧，与正片的原始全画幅或局部作像素比较；三个切点须仍有清楚的画面跳变，最后四个放大区域也须逐一吻合。

[正片原始像素测量](evidence/v2/cut-pixels.csv) · [三刀残差及两侧中位数](evidence/v2/transitions.json) · [正片解码流](evidence/v2/decoded-streams.json) · [观察册源帧误差](evidence/v3/source-check.json) · [正片播放数据](evidence/v2/playback.json) · [观察册播放数据](evidence/v3/playback.json)
