# 扇区声路 · Speaker Sectors

把一个移动的单声源分配给实际安装的水平扬声器。输入每只箱子的实测方位、接口输出号、角轨迹与单声道 WAV，即可导出逐箱音轨，并知道什么时刻应当听到哪只箱子。适合声音设计师在进场前核对接线表、运动方向，以及掉线后还能覆盖的区域。

[查看轨迹和箱位图](demo/route.png) · [五箱渲染 WAV](demo/full/speakers.wav) · [移除右后箱 WAV](demo/without-rr/speakers.wav) · [原始单声道旋律](examples/cue.wav)

![五个箱的物理位置、从成品音轨解出的移动方向及逐箱增益。背景着色标出拔掉右后箱后的覆盖缺口。](demo/route.png)

## 三步使用

需要 Python 3.12+。在本目录执行以下命令，输出目标使用尚未存在的目录。随附示例包含已经生成并可直接导入 DAW 的音频。

```sh
python -m pip install -r requirements.txt
python vbap.py inspect examples/boxes.csv
python vbap.py render examples/boxes.csv examples/lap.csv examples/cue.wav out/lap
python verify.py examples/boxes.csv examples/lap.csv examples/cue.wav out/lap
```

试着去掉右后箱。第一条命令说明哪段有缺口。第二条命令会在轨迹首次进入缺口时停止并报出采样号。第三条显式选择把缺口置零，复用同一输出目标。第 2 个输出仍留给 RR，整轨为零。

```sh
python vbap.py inspect examples/boxes.csv --omit RR
python vbap.py render examples/boxes.csv examples/lap.csv examples/cue.wav out/hole --omit RR
python vbap.py render examples/boxes.csv examples/lap.csv examples/cue.wav out/hole --omit RR --on-gap mute
python verify.py examples/boxes.csv examples/lap.csv examples/cue.wav out/hole --omit RR
```

### 换成自己的音源和箱位

- `boxes.csv` 使用 `channel,box,az_deg` 三列。通道从 1 连续编号，物理箱号唯一，CSV 行可任意排列。箱号与命令行中选取的箱号都去除首尾空白，内部空格保留。以听者前方为 0°，从上往下看逆时针为正。以扬声器声学中心为测角位置。左为正，右为负。同方位的活跃箱不能建立独立方向基。
- `lap.csv` 使用 `time_s,az_deg` 两列。第一帧时刻为 0，末帧须覆盖整个音频时长，中间时刻严格递增。填**展开角**来指定行进方向。170° 到 190° 会逆时针穿过后方 20°，170° 到 −170° 会顺时针走 340°，相同角保持不动。每段等角速度插值，增加 360° 可以多绕一周。
- WAV 接受单声道 8/16/24/32 位整型 PCM，保留原采样率。输出为交错的 PCM16 多声道 WAV。较高位深输入在量化时采用四舍六入五成双，饱和裁切计入 `clipped_channel_samples`。输出不携带标准环绕箱位掩码。用 `channels.csv` 把每个离散声道送到指定硬件输出。
- `--trace-step N` 每 N 帧记一次增益并保留末帧。默认 240 帧，在示例中为 10 ms。设为 1 可逐采样导表，增益计算始终逐采样。已有输出目录会被保护，输入或覆盖检查失败后可以修正参数原样重跑。

[混有首尾空格的接线表示例](examples/boxes-spaced.csv)中，SL 和 RR 的箱号都带空格，C 和 FL 保持常见写法。以下命令将仍在原通道禁用 RR 并按同一份表核验导出。

```sh
python vbap.py inspect examples/boxes-spaced.csv --omit " RR "
python vbap.py render examples/boxes-spaced.csv examples/lap.csv examples/cue.wav out/spaced --omit RR --on-gap mute
python verify.py examples/boxes-spaced.csv examples/lap.csv examples/cue.wav out/spaced --omit " RR "
```

### 看导出文件

| 文件 | 读法 |
| --- | --- |
| `speakers.wav` | 以 `channels.csv` 的顺序导入多轨或多声道总线，关闭自动立体声下混。示例的第 1 至 5 声道依次是 SL、RR、FR、C、FL。 |
| `channels.csv` | 显示输出通道、物理箱号、原始方位和启用位。 |
| `trace.csv` | 每行给采样号、秒数、展开方位、覆盖状态、发声箱号及每个箱的线性增益。分析音源静音片段时仍有几何增益可查。 |
| `report.json` | 每段以起点和逆时针跨度描述；包含缺口帧区间、平方增益和误差、最大相邻增益变化，以及各箱实际输出 RMS。缺口区间含起始帧且排除终止帧。 |

## 用这段旋律查接缝

5.6 秒内，单声源从 145° 逆时针走至 505°。在 1.0 秒经过后方，SL 与 RR 应平稳接力。1.8 秒正对 RR，只送文件通道 2。2.8 秒正对 FR，只送通道 3。3.3 秒正前方由通道 4 单独送出。原文件由确定性的旋律和低音合成，便于复现与追踪。

| 实测（两份导出均为 134,400 帧、24 kHz、5 ch） | 五箱 | 拔掉 RR |
| --- | ---: | ---: |
| 无覆盖弧 | 0° | SL 94° 逆时针到 FR 317° 共 223° |
| 实际静音策略导致的帧数 | 0 | 86,399 |
| 覆盖帧上最大平方增益和误差 | 4.44 × 10⁻¹⁶ | 4.44 × 10⁻¹⁶ |
| 最大相邻样点单箱增益变化 | 0.0001301 | 1.0 |
| 独立解算再量化与导出 PCM 的最大绝对差 | 0 LSB | 0 LSB |
| 可稳定反求方向的帧数 | 117,560 | 42,552 |
| 这些帧的最大方位误差 | 0.13531° | 0.03783° |

拔掉 RR 后的静音区为 `[0,67200)` 和 `[115201,134400)`。94° 和 317° 两个边缘仍可由单箱发出。选择硬静音会让边缘帧与相邻帧之间出现满幅增益阶跃，可能产生咔嗒声。缺失扇区应优先通过恢复箱子、调整箱位或更改运动轨迹解决。[五箱独立回读报告](demo/audit-full.json) · [缺箱独立回读报告](demo/audit-without-rr.json)

## 计算和验证

把相邻两只箱的水平方向单位向量作为两列组成矩阵。目标方向在两列正锥内时，系数均非负。实现按相邻方位差的正弦计算两个系数，再除以两者的二范数。恰好对准箱位时只激活该箱。开角达到 180° 或更大时，跨此开弧不建立方向基。距离 180° 不足 10⁻⁶° 的扇区按退化处理。箱位数值命中容差为 10⁻¹⁰°。

验证器不导入渲染器。它用 SciPy 重新解码成品 WAV，按原始接线表排序，使用二维矩阵直接求解各帧方向与增益。先比对 PCM（容许 1 LSB 浮点舍入差），再核对每箱 RMS、完整静音区间、通道清单及几何和电平报告。逐行核对轨迹表的采样号、时间、展开角、状态、激活箱号及每声道增益；采样间隔取自随附报告，按音频长度推算每个必需行，包括非整除步长的末帧。成功输出点名四个受检文件及实际核过的轨迹行数。反推方向时，按输入单采样的符号校正输出，取各通道幅度与物理方向的矢量和。输入绝对幅度至少 512 PCM16 码、矢量和模至少 128 码且目标可覆盖的帧才计入方位误差；其余帧仍参加 PCM 校验。

```sh
python checks.py
python examples/make_source.py
python plot_demo.py
ffprobe -v error -show_entries stream=codec_name,sample_rate,channels,duration -of json demo/full/speakers.wav
```

十项回归覆盖上述几何、PCM 和错误恢复，还验证带空格的箱号跨三个入口一致，逐一篡改轨迹时间、展开角、增益、箱名、状态或行序都能检出。往返跨越 180° 退化缺口的常幅源，边缘样本分别实解为单箱 10,000 码和缺口全零。[实测日志](demo/bench.txt)

## 进场点线

用这段 5.5 秒的点名音先确认物理接线。把 WAV 的离散通道 1 至 5 直接路由到接口对应输出，从参考席依次确认 SL 响 1 下、RR 响 2 下、FR 响 3 下、C 响 4 下、FL 响 5 下。每一时段只有一只箱发 600 Hz、峰值 −24 dBFS 的短音。时段之间留有空白，每个脉冲带 5 ms 淡入淡出。若 RR 被停用，第二时段应全静音，后续箱仍发各自原始编号对应的次数。若某段来自错误的物理位置，按箱号表查对应硬件输出。[点名 WAV](demo/linecheck/linecheck.wav) · [时段表](demo/linecheck/slots.csv)

```sh
python linecheck.py make examples/boxes.csv out/patch
python linecheck.py check examples/boxes.csv out/patch
python linecheck.py make examples/boxes.csv out/patch-hole --omit RR
python linecheck.py check examples/boxes.csv out/patch-hole --omit RR
```

`check` 用 SciPy 读回独立通道，在 5 ms 窗中计数并测量每声脉冲的边界和峰值，同时查找串到其他输出的非零样本。示例五个时段实测为 1、2、3、4、5 个脉冲，峰值均为 2,067 PCM16 码，串轨为 0 样本。追加一处错轨样本或抹去整条脉冲轨道，核验会在对应时段报错。单声道或立体声降混时仍能听到节律，但无法由此判断哪个硬件端口发声。[点名音独立回读](demo/linecheck-readback.json)

两份运动渲染和点名音均已通过 FFplay 的实时音频播放链走到文件尾。测试机器使用 SDL dummy 驱动，耗时约 5.7 秒，三次进程退出码均为 0。下列命令可在无硬件机器复验一次，现场请使用支持按号直出的多通道播放器或 DAW。[播放器实测](demo/playback.json)

```sh
SDL_AUDIODRIVER=dummy ffplay -nodisp -autoexit -hide_banner -nostats demo/linecheck/linecheck.wav
```

## 现场测听范围

数值是在等距离、同电平同延迟的单听音点模型中取得。去现场后先在参考席测量每箱方位，逐一 solo 对照箱号表，然后匹配到达时间与声压，再在参考席复听上面的四个过箱时刻和后方接力段。相邻角较大时需听声像是否塌向某箱，离轴座位需另行测听。这里未做硬件监听、延迟校准、房间声学测量或主观定位测试。普通双声道播放器的降混不能验证箱位。

## 参照与范围

| 参照 | 可对照的具体能力 | 本作范围与差距 |
| --- | --- | --- |
| [Pulkki，Virtual Sound Source Positioning Using Vector Base Amplitude Panning](https://aes.org/publications/elibrary/elibrary-page/?id=7853) | 根据扬声器方向基组合单一虚拟声源 | 实现二维点源的向量基分解；没有三维三元组及听觉实验。 |
| [Csound，vbaplsinit](https://csound.com/docs/manual/vbaplsinit.html) | 用方位表初始化阵列，可供实时合成器调用 | 采用实测方位与物理通道表，增加缺口与离线 PCM 核验；没有实时 opcode 和声源扩展控制。 |
| [SuperCollider，VBAPSpeakerArray](https://doc.sccode.org/Classes/VBAPSpeakerArray.html) | 可配置非等角阵列，并支持二维和三维的扬声器集合 | 显式保留箱号和文件通道，支持拔箱后重算扇区；限水平面、离线 PCM。 |

项目身份为 20261202-e4635f3d / P16 / G。实现、示例合成与测量由项目负责人 Codex `/root/p16` 执行，独立实用审阅由 Codex `/root/mediaengine` 执行，批次主智能体 Codex `/root` 负责登记与送审。没有真人监听数据。实测环境为 Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8、FFmpeg/ffprobe 7.1.5。[阶段记录](STAGES.md)
