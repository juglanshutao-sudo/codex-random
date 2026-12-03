# 轴上的黎明 · 三孔圈声诗

一枚渡船一样的轴，从能用手指跟上的气脉冲转到五度和音，最后把速度还给水。全曲 34 秒。先打开[立体声录音](performance/dawn.wav)，把[孔盘总谱](performance/plate.svg)放在旁边。耳机左侧是八孔的龙骨，十二孔的缆绳在中央，右侧尾流的第十六个孔一直空着。

|时间|章与独立播放|排练提示|
|---|---|---|
|0–12 秒|[缆绳松了](performance/chapter-01.wav)|左边先独奏。风门两次收短又放开。从第 3 秒起，中间有人接句，约 6 秒后右边才进。|
|12–22 秒|[水面提起](performance/chapter-02.wav)|14–18 秒维持每秒 20 转。左、中两声部对应 160 和 240 Hz。约 18 秒转轴短暂下沉，三个声部一起回升。|
|22–34 秒|[把风还给水](performance/chapter-03.wav)|转速下落，尾流漏掉的那一拍逐渐拉长。30 秒后首章的风门短句回来，中央先收声，左边最后离开。|

**逐圈听**　[龙骨](performance/stem-keel.wav)　[缆绳](performance/stem-rope.wav)　[尾流](performance/stem-wake.wav)。三条分轨是同一起点的单声道 PCM，共用同一个母带增益。按谱中等功率声像相加即可逐样本还原立体声。连续聆听请播放整轨，独立文件的播放器可能在换曲时留空隙。

## 排练同一转

打开[一转展开谱](performance/rehearsal.svg)，播放[九秒分轨听辨](performance/study.wav)。取自正片 14–16 秒的同一个乐句在 0、2.35、4.70、7.05 秒分别演奏龙骨、缆绳、尾流和合奏。前三段保留原来的声像和电平，第四段可与正片直接比对。

沿展开谱手指数一周。龙骨每格 45° 过一孔，缆绳每格 30° 过一孔。尾流平常每 22.5° 过一孔，到了 157.5° 至 202.5° 之间的等待时间会加倍。它每秒平均通过 300 个孔；图上把这个通过量与等距两圈的 160、240 Hz 分别标出。依次播放每圈再合奏，可在同一时间、音量和转速条件下辨认每个声部。每次改谱会重算曲线、听辨段、展开谱和盘图。

## 重演或改谱

自带录音可直接播放。重新生成需要 Python、NumPy 和 SciPy，本次环境为 Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0。所有命令在项目目录执行。

```sh
python -m pip install -r requirements.txt
python siren.py score.json --out replay
python check.py score.json replay
python probe.py
python recovery.py
```

[曲谱](score.json) 中 speed 的每对数字是“秒、转/秒”，相邻节点间线性加速或减速。各圈 degrees 用角度列出每一个孔中心，hole_width 和 nozzle_width 是两种开口的圆周角宽。valve 的第二个值表示风门开度，0 为闭合，1 为全开。在两个节点间移动孔、删掉一个孔或改一段风门，再生成一份新的输出目录即可比较。下列命令分别补回尾流的 180° 孔、将整条速度曲线加快四分之一。变奏脚本会拒绝覆盖已有谱文件。

```sh
python variation.py score.json filled.json --restore-wake
python siren.py filled.json --out filled
python variation.py score.json faster.json --speed-factor 1.25
python siren.py faster.json --out faster
```

补孔前后先听 stem-wake.wav 的 30–33 秒，或比较两幅盘图的 180° 位置。加速后的 14–18 秒应为每秒 25 转，龙骨的基音为 200 Hz。输出支持 `--rate 48000 --oversample 8`。曲谱各时间曲线须递增，并完整覆盖总时长。重叠孔会报告圈名，改开孔宽度或挪开孔中心即可重试。使用不同目录可以同时保留两版。复用同一输出目录时，渲染器先检查整份曲谱，再在相邻的临时目录写齐所有制品后发布。缺字段或写入失败会保留旧版，成功的再版会清理被重命名的旧分轨，并保留自加的排练笔记。

每份演出带着自己的 [score.json](performance/score.json) 和 [edition.json](performance/edition.json)。后者保存 11 个文件的 SHA-256 与渲染参数。单独复制整个 performance 目录后，可用上述渲染器按其中的曲谱重演，用 `python check.py performance/score.json performance` 验证同版曲谱、图与音频。

## 声音从哪里来

转过的圈数等于速度曲线的分段精确积分。孔中心与喷口的角距离决定通孔与喷口相交的区间长度，将长度除以喷口宽，就得到气流开度。三个孔圈在同一个角时钟上连续运行，章界直接从母带切分。默认每输出样本先计算四个角位置，经 Kaiser 窗多相重采样抑制折叠，再叠加受气流驱动的确定性微弱风噪和不同的管身共振。声音、孔位、短句和三行章诗均为本项目生成。模型以角向长槽近似通孔，用线性滤波拟合管身，实验结论限于数字模型。

## 实测与参照

- 20 转/秒试件出现 160、240 Hz 峰。两环的半开时刻误差均为 0 个输出样本。移除八孔之一后，38 个内部整周都测到七次开口，长间隔每 1200 样本返回一次。24 kHz 与 48 kHz 独立合成后同率比较，稳态纯孔流的相对均方误差为 −82.94 dB。[原始读数](evidence/bench.json)
- 回读录音获得 816000 个立体声帧。分轨按谱相加、三章按顺序拼接，两者都与整轨逐样本相同。三章峰值分别为 −4.24、−1.31、−2.90 dBFS。[逐章读数](evidence/recording.json)
- 浏览器实测和监听条件见[阶段记录](evidence/process.md)。总谱为可放大、可打印的 300 × 200 mm SVG，角尺和开口弧宽与谱面数据对应。
- Smithsonian 的声笛馆藏解释旋转盘如何反复开放气流。这里用可测的过孔次数作频率基准，实物中的漏气和机械噪声没有实测对应。[The Acoustic Siren](https://amhistory.si.edu/science/sirens.htm)
- Iowa 的 Seebeck 课堂装置可把喷气位置换到不同孔圈。总谱同时保存三圈独听的分轨，可比较同速下孔数与音程；演奏者对真实喷嘴的连续手势仍需用曲线录入。[Seebeck Siren](https://instructional-resources.physics.uiowa.edu/3c2030-siren-disk-seebeck-siren)
- Toronto 的双笛馆藏提供多个发声单元共用转动关系的器物参照。此作把加、停、缺一孔写进同一时间谱，尚未量测实体器物的辐射方向或音色。[Double Siren](https://utsic.utoronto.ca/wpm_instrument/double-siren/)

批次 20261202-e4635f3d，槽位 P11，类别 A（声音作品）。负责人 /root/p11 完成谱、合成器、孔盘与回读验证；/root 负责本批协调与版本冻结。独立实演评审 /root/mediaengine 复演整轨、分章与两种变奏，并定位失败覆盖旧版本的问题。详细立项出处见 [charter.json](charter.json)。
