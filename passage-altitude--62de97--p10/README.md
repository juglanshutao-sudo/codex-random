# Passage Altitude · 越岭

一段可以听见坡向的山地旅程。戴耳机打开十二秒原创作品 [《暮肩》WAV](examples/evening/journey.wav)。持续的簧声在上坡时向右、下坡时向左，低声部维持开放五度。到达第一处山顶时，右侧三颗清亮的高音依次升起。鞍部由左侧下行的空木声标出。2.950、4.450、7.825 秒是三个离散地标，可以对照[时间码](examples/evening/landmarks.csv)重听。

## 制作自己的旅程

需 Python 3.10+、NumPy（实测 2.3.5）。无网络服务或外部采样素材。在项目目录运行：

```sh
python -m pip install numpy==2.3.5
python passage.py my-ridge --seed 61 --seconds 24 --relief 25
python passage.py my-shoulder --profile examples/shoulder.csv --seconds 12 --relief 35
python -B -m unittest -v
```

选择尚不存在的输出目录；程序一次导出完整音轨、地标、可重用的地形 CSV 和渲染记录。把导出的 profile.csv 传给 --profile 可再演同一路线。距离从零开始严格递增，单位为米，高程为米，可低于海平面。支持 2–100,000 个点、4–180 秒。原始距离决定到达时刻，首尾留出 0.20 秒和 1.30 秒。音频为 22,050 Hz、16 位、双声道 PCM。landmarks.csv 中 sample 为从零开始的采样帧号；record.json 提供实际帧数、峰值、均方根和 WAV SHA-256。不同 NumPy 或浮点平台可能带来最低位差异。

## 声音与地形

四层相互独立的种子噪声经过五次平滑插值，提供山脊、肩部与细小起伏。读入自定义 CSV 时保持原始折线。通过 2% 路长的移动区间估计平均坡度，以连续等功率声像和谐波强度表现坡向。连续音高在五声音阶节点间滑行，跟随剖面相对高度。每次逆向升降至少 --relief 米才确认一个地标；低于幅度的涟漪不反复发声。平顶取首个最高点。此处 col 指一维剖面的局部低点，真实山口还需横向地形。高度不用于导航、测绘或无障碍安全判断。

标准例的最高采样幅值为满刻度的 0.281，保留了足够动态余量。上坡、平地、下坡、采样密度变化和折返点见证据。用听觉符号串联连续地势的艺术目的来自原创创作；没有受众听辨研究，不能据此报告地标识别率。

## 参照与设计取舍

批次调研查看了以下原项目的 README/示例。没有拷贝其实现、录音或模型。

- OpenSimplex 示范了用种子生成连续场；此作采用一维分层平滑值噪声与可重读 CSV，还原同一段旅程。[项目](https://github.com/lmas/opensimplex)
- SuperCollider 区分控制信号与合成器。这里让连续坡度声像与离散地标独立发声，再由相同的软限幅混合，无实时演奏或插件系统。[项目](https://github.com/supercollider/supercollider)
- SCAMP 提供明确的音乐时钟与事件控制。地标以距离投影到绝对采样帧，直接从渲染器导出 CSV；当前只产生声音与提示表。[项目](https://github.com/MarcTheSpark/scamp)

## 版本与验收

负责人 /root/p10，批次 20261201-62de97，A 类。V0 先以平地、抖动山顶和双峰剖面验证带回差的转折识别，结果分别为零、一、三个事件。[原始输出](evidence/v0.txt)

V1 把距离域剖面、声部、地标、分块渲染和可重读成果连成完整工作流。《暮肩》由项目内原创八点曲线编成，音源全部程序合成。四项自动测试验证声道强弱、真实 PCM 帧数与峰值、重演、地标帧精度以及加密同一折线后保持事件。宿主没有 /dev/snd，默认 Pulse 路径受限。SDL 虚拟声卡的播放检测只验证解码与时钟，听众可用随附 WAV 独立试听。[单测](evidence/tests.txt) · [FFprobe](evidence/ffprobe.json) · [播放](evidence/playback.txt) · [渲染测量](evidence/render.txt)

## V2 输入修正与 V3 地标听辨

独立评审发现多列 CSV 被静默接受。V2 改为逐行检查列数、坐标范围、有限性与里程顺序；例如第三行有多余观测值会在写出作品之前以行号报错。V3 保留按距离推进的原作，并为地标拥挤的剖面增加逐个听辨的编排。用下列命令从第 1 个地标试听 3 个，单次可选最多 32 个。

```sh
python passage.py listening-take --profile examples/shoulder.csv --seconds 12 --relief 35 --audition 1 3
```

[单独试听峰与垭口](examples/evening/audition.wav) · [对应旅行帧和试听帧](examples/evening/audition.csv)。每两秒开始一个提示音，后段留有静音。record.json 给出相邻发音窗口重叠的次数和最短起音间距。极近的峰、谷、峰在原时钟可能落在同一帧，试听仍使用三个不同的时槽。测试读回 PCM 核对时长、间隔、静音和峰值；示例原作 WAV 与 V1 逐字节相同。尚无真人听辨实验。[最终测试](evidence/final-tests.txt)

## 最终验收

V3 代码版本 `ceaeb2d3ed05` 已完成独立复验。12 秒原创立体声，三个地标的原始帧与逐个试听位置可对照。 [初审、修正与复验记录](reviews/README.md) · [项目元数据](project.json)
