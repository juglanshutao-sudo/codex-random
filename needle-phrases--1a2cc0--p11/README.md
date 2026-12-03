# 针尖断句 · Needle Phrases

把同一段原创声音搓成四拍短句。九个关键帧写唱盘手的位置，十六个推子格写混音手的开合。可用鼠标、触屏或键盘编辑，回放并将声音导入采样器或 DAW。

**运行**　直接用现代 Chromium、Firefox 或 Safari 打开 `index.html`，按 **Play phrase**。项目为本地静态文件，运行时零包依赖。若浏览器限制本地文件，可在本目录运行 `python -m http.server 8000 --bind 127.0.0.1` 后访问 [本地编辑器](http://127.0.0.1:8000)。浏览器播放需要点击。实际界面验证为 Chromium。

## 从谱到 WAV

1. 选择 **Open pendulum**。聆听整小节，向上为推，向下为拉，水平为停盘。纵轴百分比指向一秒原创音源，0% 是第一帧，100% 是末帧。
2. 改选 **Copper stencil**。九点位置与上一谱相同，推子只让前推通过。用 **Hear source** 对照未经搓奏的原声。
3. 点选或拖动关键帧，或用 **Keyframe / Source position** 输入精确百分比。图上焦点可用左右键选点、上下键微调 1%，按住 Shift 调 10%。默认每两个关键帧相距半拍。用 **Point time** 把选中内部点提前或延后一格，也可在图上按 Alt + 左右方向键。时间与推子都按 1 e + a 划分，一格为十六分音符；关键帧不可越过邻点，首尾固定。
4. 调整 45–180 BPM，给短句命名，点击 **Download WAV**。**Score SVG** 为逐拍轨迹与开合图，**Beat CSV** 给出每拍的起止位置、开放格数、RMS、峰值与三个频段的 RMS 幅度。
5. **Save score JSON** 保存可重演的谱，**Open score…** 重新打开。原声可点 **Source WAV ↓** 单独导出。同一浏览器来源允许本地存储时，会记住最近的有效编辑。新选预置覆盖当前编辑，便携副本请保存 JSON。导入错误保留当前谱。

## 把转向推迟一格

选择 **Open pendulum**，在 **Keyframe** 选 P2，将 **Point time** 从 Beat 1 & 改为 Beat 1 a。首个前推延长、回拉缩短，第二拍重新回到原来的轨迹。直接选择 **Afterbeat hinge** 可重听该结果。两份 WAV 总长均为 2.5 秒，推子和所有位移值相同。此例中推迟一格等于 156.25 ms。两个相邻点之间没有多余时间格时，时间控件锁定；可先移动相邻点腾出一格。

## 可试听的同源作品

| 短句 | 动作和可听差别 | 成果 |
| --- | --- | --- |
| Velvet relay | 上推、短回、再上推，中部停盘，末拍出现重音 | [声音](examples/velvet-relay.wav) · [谱](examples/velvet-relay.json) · [图](examples/velvet-relay.svg) · [逐拍频带](examples/velvet-relay.csv) |
| Open pendulum | 四次往返，回拉段也发声 | [声音](examples/open-pendulum.wav) · [谱](examples/open-pendulum.json) · [图](examples/open-pendulum.svg) · [逐拍频带](examples/open-pendulum.csv) |
| Copper stencil | 与 Open pendulum 同轨，四个回程全静音 | [声音](examples/copper-stencil.wav) · [谱](examples/copper-stencil.json) · [图](examples/copper-stencil.svg) · [逐拍频带](examples/copper-stencil.csv) |
| Afterbeat hinge | Open pendulum 的首个转向延后一格，第一拍最后一格快速回拉 | [声音](examples/afterbeat-hinge.wav) · [谱](examples/afterbeat-hinge.json) · [图](examples/afterbeat-hinge.svg) · [逐拍频带](examples/afterbeat-hinge.csv) |

[独立原声 Wax syllable](examples/wax-syllable.wav) 是由本项目编写的声带谐波、移动共振峰及种子为 197071 的呼气噪声生成。每次生成时长 1 秒、单声道 32 kHz。四个编曲均为本项目原创，未使用第三方录音、旋律、字体文件或外部素材。这里提供的原声和示例音频按 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) 提供，可以带入自己的作品。代码为本仓项目新写，程序运行和图形绘制仅依赖标准浏览器功能。

## 计算约定与边界

输入 JSON 的实际实例见上方谱。固定半拍谱的版本号为 1。可变时间谱的版本号为 2，同时保存 `timing`，含九个严格递增的整数，首尾分别为 0 和 16。两种谱的 `source` 为 `wax-syllable-1`，`name` 长 1–64 字符，`bpm` 为整数，`positions` 为九个 0–100 实数，`gates` 为十六位 0/1 字符串。输入文件上限 100 kB。端点不可瞬移，轨道始终连续。音源与节奏都可不依赖音频设备重算。

输出帧数为 round(32000 × 240 / BPM)。读头在源样本之间线性插值，斜率同时控制音高与速度。相邻关键帧相同的整段为停盘静音。每段连续发声区在有效区内用 3 ms 线性起落，所有关闭区严格为零，最长短句约 5.33 秒。频带表按输出采样钟切拍，每拍用 256 点 Hann 窗和无重叠 FFT 分段，尾窗补零，带内功率按窗能量校正后取均方根；范围 0–500、500–2000、2000–16000 Hz（最后包含 Nyquist）。这是线性读头演奏器，快推高频可出现混叠。当前仅自带一段源音，一小节 4/4，暂未支持外部声音、实时 DVS 或保音高拉伸。

## 复验与阶段

在本目录运行。Node 用于离线生成和逐帧测试。真实 PCM 审计需 Python 3 和 NumPy，浏览器审计需 Python Playwright 与 Chromium。环境可通过 `CHROMIUM=/path/to/chromium` 选可执行文件。

```sh
node tests/v0.cjs
node examples/make.cjs /tmp/needle-phrases-renders
python tests/audio.py
python tests/browser.py /tmp/needle-phrases-screens
node tests/timing.cjs
python tests/afterbeat.py
python tests/mobile_errors.py
python tests/retime_browser.py /tmp/needle-phrases-v3-screens
sha256sum -c evidence/v3-source.sha256
```

- V0 将斜坡、脉冲、停盘、关门和非整拍尾帧作为预先固定的反例，逐帧最大误差 0。[承诺、参照与四种设计](evidence/design.md) · [输出](evidence/v0.txt)
- V1 加入可键盘和触屏编辑的读头、独立推子、Web Audio 回放、WAV/SVG/CSV 与谱交换。96 BPM 三首均为 80,000 帧，回拉关门得到 0 RMS；独立 NumPy FFT 重算三份频带表与导出差低于 0.00002。[PCM 证据](evidence/audio-v1.txt) · [浏览器证据](evidence/browser-v1.txt)
- 实际使用桌面与手机视口编辑并播放；桌面焦点、非法速度与手机减少动效均已操作。浏览器将实际 PCM 送入 running 的 AudioContext 并收到 ended。声音验证采用数值对照，未组织人耳盲听。[桌面](evidence/desktop-v1.png) · [手机](evidence/mobile-v1.png) · [输入错误](evidence/error-v1.png)
- V2 复现独审报告的手机错误提示跨屏，将速度与位置错误放在输入框下 6 px，纠正后可直接播放。[独审意见](reviews/design-v1.md) · [修正前](evidence/mobile-bpm-v1-observed.png) · [修正后](evidence/mobile-bpm-v2.png) · [对照测量](evidence/mobile-v2.txt)
- V3 提供定位至十六分音符的内部关键帧，更新实际回放、SVG、逐拍 CSV 和 JSON 交换。三个 V1 WAV 导出逐字节相同。新作音频与独立重建最大幅值误差约 0.000030。[PCM 和读头核验](evidence/timing-v3.txt) · [界面操作](evidence/browser-v3.txt) · [手机](evidence/mobile-v3.png) · [桌面](evidence/desktop-v3.png)
- [阶段记录与独立复验入口](evidence/iterations.md) 中含冻结版本、旧版本回读办法和待验事项。
