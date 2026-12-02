# Carrier Letters · 楼有一张嘴

一只红手套独自上了九楼。门厅贴出失物招领之后，升降机读正面，雨槽隔着窗看纸背，最后通风管把纸卷进格栅。三段英文声音诗，共 47 秒。随着干声渐隐，最后一句完全交给风管。左、右声道各有一片不同的房间反射，建议用耳机听空间交接。

**播放**　先直接打开[中英字幕演出版](release/captioned.mp4)，或下载[无损立体声母带](release/master.flac)。播放器的章节菜单可跳到升降机（0:00）、雨槽（0:16）和风管（0:32）。[可复制字幕](release/captions.vtt)同时记录了转场声响和台词。[原作及演出谱](score/letters.json)给出每句的干湿比例、停顿、位置及中文翻译。

**独听**　[声音对照带](release/comparison.flac)取每幕第一句，依次播放等均方根电平的干声、同一时间位置的原载波、纯湿声。每项间隔约半秒，两幕间隔约一秒。[对照带时间表](release/comparison.vtt)可随文件打开。先听马达齿音、雨点的短促撞击、风机叶轮的颤动，再听说话的重音在三种材料中留下的痕迹。

## 从源文件重演

在本目录运行。播放只需支持 H.264/AAC 或 FLAC 的媒体播放器。渲染需要 Python、NumPy、SciPy、带 flite、libass、libx264、drawtext 滤镜的 FFmpeg，以及 DejaVu Sans 和 Noto Sans CJK SC。实测 Debian、Python 3.12.14、FFmpeg 7.1.5、Flite 2.2、NumPy 2.3.5、SciPy 1.17.0。项目无需网络或麦克风。依赖清单供独立环境安装。

```bash
python -m pip install -r requirements.txt
OPENBLAS_NUM_THREADS=1 python probe.py
OPENBLAS_NUM_THREADS=1 python render.py --out .work/rebuild
python verify.py --release .work/rebuild
cmp release/master.flac .work/rebuild/master.flac
ffplay -autoexit release/captioned.mp4
```

用 `ffplay -nodisp -autoexit release/comparison.flac` 可独听 A/B。实际回放验证命令为 `python verify.py --playback --save evidence/playback-local.json`，用时约 47 秒。程序把整首母带交给 FFplay，将 SDL 音频设备回调写入临时文件，逐字节寻找原始双声道 PCM；结束后的短暂静音让播放器送完最后一个缓冲区。需要 ffplay 的 SDL disk 音频驱动。硬件扬声器与人耳辨词能力需要另外试听。

## 如何制作

目标是让声音诗听众听见同一组文字如何从送话人转移到建筑本身。十二句台词由本地三种合成声线发音。升降机含转速起伏的谐波齿轮纹、雨槽含随机抵达的阻尼滴响、风管含风轮颤动与管道泛音，全部以种子生成。没有外部录音素材。

每 8 ms 分析一次 32 ms Hann 窗的语音与载波，将功率按 32 个 ERB 刻度的三角带积累。载波经局部平滑和长期均值共同归一，再乘上语音包络，保留一部分环境波动。窗间重叠还原纯湿声。段落自带声像和短反射；成片只统一缩放一次。最后两句纯湿声的目标是让材料仍然发得出末句。每位听众能辨出几个字，须由盲听实验回答。

可修改分节谱中的 `wet`（0 至 1 的等功率混合进度）、`rest`（秒）、`pan`（−1 为左，+1 为右）与 `bands`（4–72），然后重新导出到单独目录。声线名字以本机 FFmpeg 的 flite 列表为准。台词时长由本机生成的实际 PCM 决定，字幕和章节跟着重算。

## 参照、取舍与证据

- Audacity 的声码器演示用可控的载波和声道比较合成结果。这里为同一句保留未经处理的独听载波，可直接听出三种材料的差异。通用声码器能即时试听参数，本作写定一条演出谱，每次改动需要离线导出。[Vocoder](https://manual.audacityteam.org/man/vocoder.html)
- SciPy 给出短时傅里叶变换与窗重构的关系。本作固定窗长、步长和可复用频带；快速擦音仍会受到窗长和湿声滤波的限制。[ShortTimeFFT](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.ShortTimeFFT.html)
- FFmpeg 文档说明 Flite 的本地声线和文本输入能力。三个角色共用英文合成体系，情绪节奏主要靠台词长短、留白和混音塑造。中文随字幕呈现。[FFmpeg flite](https://ffmpeg.org/ffmpeg-filters.html#flite)

[V0 带宽对照](evidence/probe.json)和[五段试音](evidence/probe.flac)使用同一句话与同一条升降机载波。由 8 增至 32 个频带，独立读出的谱形误差由 8.25 降至 4.66 dB。该结果只描述这一句的分析尺度。V1 将三种材料、十二句、双语字幕、时间码和母带写出；[测量](evidence/v1.json)列有声道分离、偏置、峰值、逐幕干湿语音节律与文件摘要。[画面实帧](evidence/caption-frame.jpg)取自成片第 3 秒。验收包括完整播放器回放、双语逐句对齐、静音调制或载波产生静音、最终两个声道不同。

V3 在两次换幕时让三下轻敲穿过声像。接收方的材料先在前一幕的尾部隐约出现，再进入下一幕的房间。台词之间的手套有了一条听得见的路线。以 `OPENBLAS_NUM_THREADS=1 python compare_joins.py` 重建[转场对照带](evidence/handoff-before-after.flac)；顺序是马达到雨槽的直接剪接和接力版，然后是雨槽到风管的同一对照。接点前后各取 40 ms，接点电平从 −63.6、−64.1 dBFS 变为 −31.0、−34.3 dBFS。[原始测量](evidence/handoff.json)

字幕字号由 15 增至 25，视频首帧时间由 80 ms 对齐到零，两行字幕随声音读出。[新版实帧](evidence/caption-frame-v3.jpg) · [六个发布文件重新生成后的摘要](evidence/rebuild-v3.json) · [完整回放测量](evidence/playback-v3.json)。回放记录用本项目作者的 Ed25519 公钥校验完整性，可运行：

```bash
openssl pkeyutl -verify -pubin -inkey evidence/playback-public.pem -rawin \
  -in evidence/playback-v3.json -sigfile evidence/playback-v3.sig
```

独立审查用 72 带重渲染发现最低频段的滤波器落在两个 FFT 采样点之间，造成除零。原条件下 64–72 带均可重现。修正后，遇到这种情况便在每个 FFT 单元的 ERB 区间上对三角权重积分，保留每个频带的支撑与频谱分配。[逐项回归数据](evidence/band-range.json)覆盖全部 69 个整数设置。运行 `OPENBLAS_NUM_THREADS=1 python check_bands.py --renders` 可重建 32、64、72 带的整首演出，校验 32 带的六个文件与发布版逐字节一致。

负责人为批次 20261201-7f42d6a9 的 P11 作者。独立审查由批次维护者登记。源码和原创作品的授权范围见 [LICENSE](LICENSE)。

[独立审查、发现的问题与复验](reviews/README.md)
