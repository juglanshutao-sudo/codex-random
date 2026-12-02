# 伞骨下的四时 · Under One Red Roof

[观看原创短片 / Play the film](film/under-one-red-roof.mp4) · [逐镜联系表 / Contact print](film/contact-sheet.jpg)

春雨中，一位撑伞的路人与河岸上的小鸟相遇。六个镜头跟随这顶红伞度过一年。片长 **25.2 秒**，无对白，带原创立体声。播放器支持暂停、静音和逐次拖动。图像联系表可逐镜静态阅读。

## 重渲染

从本目录运行，需要 Python 3.10+、Pillow 10.1+、NumPy 以及带 libx264 和 AAC 编码器的 FFmpeg。观看已导出的 MP4 无需 Python。

```sh
python render.py
python render.py --shot leave --output autumn.mp4 --sheet autumn.jpg
python render.py --sheet-only
python evidence/probe.py
```

[镜头谱](score.json) 的数组顺序决定剪辑顺序。每一项包含时长（秒，必须落在整帧上）、横移量（像素）、场记、音符（本镜秒数与 MIDI 音高）和鸟鸣起点（本镜秒数）。飞行镜头的 `airborne` 为离地、落脚或离开画面的相对时刻，0 对应本镜开始，1 对应结束；两个值可随节奏调整。落脚帧同时触发伞骨回弹与落脚拟音。每一镜可单独渲染，图片由编码后的交付文件抽出。节奏和声音由同一时间轴驱动。复制该谱并传入 `--score my-score.json` 和 `--output my-film.mp4 --sheet my-print.jpg` 可制作自己的剪辑。编辑已有镜头可调整声画节奏；新画面需要在绘图源码中作画。

[pictures.py](pictures.py) 绘制纸纹、活动景片、树木、雨雪、防雨区域与角色。[sound.py](sound.py) 用噪声、弦音泛音和滑音生成全部声轨。[制作与参考记录](making.md) 收录取舍和检验标准。


## 观片与核验

当前电影和主联系表为 V3。独立评审所看的 V1、作者返修的 V2、以及当前版本在 `evidence/` 各有独立命名的抽帧和摘要。使用 `python evidence/check.py` 检查镜头谱的边界和两个落脚点。使用 `python evidence/sync.py` 测量成片解码声轨在落脚时刻的频带能量。

[无字起飞连帧](evidence/v3-flight.jpg) · [灰阶季节对照](evidence/v3-seasons.jpg) · [独立评审](reviews/ordinary.md)
