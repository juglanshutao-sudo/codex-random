# 最后一枚零钱

47.8 秒原创立体声短作。柜台前的人点了三下零钱。三枚币接着在木桌、瓷桌和钢板桌上分别打转。它们每次都停得很急，桌面却来得及多响一下。最后一次停转后，请再等三秒。**[播放完整作品（FLAC）](audio/last-small-change.flac)**

## 落稳的七秒

**[连听三幕落稳](audio/settle/mix.flac)**　[只听触地](audio/settle/contact.flac)　[只听桌体与币身余响](audio/settle/resonance.flac)　[只听滚擦](audio/settle/friction.flac)

四个文件均长 7.10 秒，以木、瓷、钢的顺序接续三幕的最后 1.20 秒及落稳后 0.80 秒。每段之间留 0.55 秒空白。保持播放器音量，先听一次总混，再换独奏。四个版本的落座都在 **1.20、3.75、6.30 秒**。三幕共鸣过 −60 dBFS 的时刻依次相差约 130、294、427 毫秒；滚擦在落座处收住。该阈值用于定位声音，不代表人耳在所有环境中的听阈。

## 播放与复现

在本目录运行以下命令。发行音频可直接用支持 FLAC 的播放器打开。生成器需要 Python 3、NumPy 和可执行的 FFmpeg，验证另需 ffprobe。制作环境为 Python 3 和 NumPy 2.3.5。所有输入都在本目录。

```sh
ffplay -nodisp -autoexit audio/last-small-change.flac
python3 -B compose.py --score score.json --out audio
python3 -B verify.py audio
python3 -B roundtrip.py
```

只听桌面的余响，可将首条命令末尾改为 `audio/stems/resonance.flac`。只看最后一次停转，可用 `ffplay -nodisp -autoexit -ss 39 audio/last-small-change.flac`。输入 [score.json](score.json) 可改编起转和落稳秒数、触地数、声像、硬币及桌面的模态频率、振幅与衰减时间。改编版请另指定输出目录。verify.py 的已知时刻和触地总数针对本次发行。

## 听辨导览

|段落|听哪一个细节|
|---|---|
|开门 · 0.46–1.44 秒|左手边三下扣桌，前两下相隔 0.37 秒，后两下相隔 0.61 秒。记住后面稍长的空隙。|
|一幕「抽屉合上」· 2.25–10.85 秒|薄铜币在榉木上打圈，从偏左收向内侧。低低的木腔与短铜响同时落下，起初还来得及把它们分开。10.85 秒落平。|
|二幕「白瓷数钱」· 13.85–25.60 秒|对面柜台先响了一下，右侧的小镍币才开始转。瓷面的长亮音跨过了下一次撞击；25.60 秒后还留着瓷响。|
|三幕「空桌收摊」· 28.80–41.95 秒|厚黄铜币从左向右越过桌心。薄钢板的低频起伏占据下方，摩擦从一下一下的砂声逐渐并拢。最后一个落座声在右侧。|
|回返 · 45.15–47.80 秒|木桌三击回来，间距与开头相同，振幅更小，位置更靠中间。听到第三下后还有近一秒的静默。|

三条分轨的起点均为作品零秒，以原增益叠加能逐样本重建混音。可在任意音频工作站对齐起点，用独奏按钮换听。

- [触地](audio/stems/contact.flac) 只放短促擦边、落座和手点，最容易数出加密节奏。
- [桌体和硬币共鸣](audio/stems/resonance.flac) 保留木腔、瓷音和薄板尾响，以及短时的对侧反射。
- [滚擦](audio/stems/friction.flac) 承担沿桌移动的噪声。最后一圈结束时，这条声部先归零。

[事件谱 CSV](audio/events.csv) 每行一次触地或手势。frame 从零计；声像 −1 为最左，+1 为最右。rim 表示擦边，seat 表示落稳，tap 和 return 表示开头及幕间手势和结尾回声。可对看从发行 FLAC 解码生成的[对数频谱图](evidence/v1/spectrum.png)，三组竖纹间距逐渐收缩，开头和结尾各有三道独立的细纹。

## 立项与制作

在一个动作上花近一分钟，目的是让听众有时间改变注意力。第一遍容易跟着数，第二遍可听同一次落稳之后，木、瓷和空薄板各自还留了多少尾声。最大的风险是把整件事做成三遍电子节拍。为此，声部共用一条接触时间线，同时让桌体延音和随旋转起伏的滚擦各有不同的退场时刻。材料名称和三枚硬币为作曲设定，精确的实物辨认能力仍待盲听。

每一幕给定起点 S、落稳时刻 T、擦边数 N 和指数 p。序号 k 从 0 到 N，其触地时间为 `T − (T−S)(1−k/N)^p`。第 N 次触发落稳。三幕的 p 为 2.15、2.26、2.13，是为几十秒时长重新拉开的节奏参数。桌体与币体采用不同的阻尼模态叠加，触地激发细碎噪声，旋转相位又使滚擦声按同一节奏开合。固定随机种子让细部可复现。声音、参数、事件谱和代码均为本项目原创，未使用实录、外部采样或他人的实现。项目未另行声明发行许可证。NumPy 采用 BSD 三条款，FFmpeg 许可由使用的构建决定。

## 对照与取舍

2026-12-03 实际查阅下列原始资料。两篇论文打开 DOI 所指 APS 的摘要，Cook 资料打开作者托管的讲义 PDF 第 10–12 页。

- Easwar、Rouyer、Menon 以高速影像测量圆盘与环在不同表面上的运动，报告了接近终止时进动率的幂律增长及条件差异，并讨论滚动摩擦。本作借用有限时刻前加速的形状，以离散接触让耳朵能跟上。指数经作曲选择，缺少实物影像拟合。[Speeding to a stop](https://doi.org/10.1103/PhysRevE.66.045102)
- Caps 等同时跟踪倾角、角速度和进动，考察质量及接触面的影响，并给出滑动耗散的实验解释。两项研究在耗散机制上的判断有差别；本作把滚擦交给独立声部，没有求解质量、倾角、滑移与耗散的耦合，也没有据此推定真实材料的参数。[Rolling and slipping motion of Euler’s disk](https://doi.org/10.1103/PhysRevE.69.056610)
- Perry Cook 的 PhISEM 将碰撞激励、能量衰减和系统模态拆开。我们据此把瞬态和可长留的共振分别制作，让听者有独奏入口。事件时刻由确定性谱线指定，参数手工调音；尚未做教学示例中的实测模态校准或统计粒子碰撞。[GameSoundCon 讲义](https://www.cs.princeton.edu/~prc/ChucKU/PerryCookPhysicalModelingGameSoundCon2014.pdf#page=11)

## 阶段验收

**V0 · 有限时刻能否听出一次截断。** [prototype.py](prototype.py) 以 16 kHz 制作 3 秒双声道干声，逐次缩短 19 次触地的时距。运行 `python3 -B prototype.py` 会重做[原型音频](evidence/v0/clock.wav)和[逐次间隔](evidence/v0/clock.csv)。首末间隔从 205 ms 缩到 5.5625 ms，第 40,000 帧后解码峰值为 0。当时仍只有一种没有余响的脉冲。[原始检验](evidence/v0/check.json)

**V1 · 一次播放走完三幕。** [compose.py](compose.py) 加入三组物体、匹配旋转相位的滚擦、桌面反射、落稳声与开头三击的回返。全曲 44.1 kHz、16 位双声道，每轨 2,107,980 帧。验收要求三段时距逐次递减、各有一次落稳、色彩与空间有变化，预定停顿全零，三轨之和等于发行混音。[格式探查](evidence/v1/ffprobe.json)

[verify.py](verify.py) 从 FFmpeg 解码后的触地分轨独立检测起音，再和谱面比对。124 个起音全部检出，最大定位偏差 2 帧。三幕实测最后间隔分别为 4.989、3.175、3.968 ms。总混峰值 −1.366 dBFS，超过 −60 dBFS 的 50 ms 窗口中，RMS 第 95 与第 5 百分位相差 30.39 dB。三轨叠加误差为 0。重渲染的 PCM 摘要一致；把谱面第一击挪晚 80 帧时，验算因 79 帧的可测偏差失败。[完整测量](evidence/v1/audit.json) · [重渲染及反例](evidence/v1/roundtrip.txt)

**回放记录。** 在有声卡的机器可直接运行上方的 FFplay 命令。制作节点尝试打开系统音频设备时，PulseAudio 无法建立连接，当前会话也无法感知工具传递的音频。另用 `python3 -B playback.py` 驱动 FFplay 从头放完整首曲至 SDL 磁盘声卡，回读首个到末个非零样本间的 2,034,449 个立体声帧，与独立解码逐帧相等。频谱图已打开核查。当前试听证据覆盖软件播放路径；人耳试听待补。[设备尝试](evidence/v1/device-playback.txt) · [回放读回](evidence/v1/playback.json)

**V2 · 落稳对照。** V1 的三份独奏均从作品零秒开始，比较各幕余响需要分别定位。根据独立评审，V2 从发行文件原样截取 12 个双声道片段，按相同位置组装成上方四条短带。没有单独归一化、声像重置、交叉淡化或淡入；每条带中的 264,600 个素材帧均和原录音相应左右声道逐样本相等，另有 48,510 帧全零间隔。触地分轨的阈上余响依次为 2.56、2.56、2.59 毫秒。图像、素材说明和三份整轨仍可用作溯源。[剪辑点（采样帧）](audio/settle/cues.csv) · [V2 实测](evidence/v2/payload.json)

复验命令为 `python3 -B settle.py export`、`python3 -B settle.py check`，播放命令为 `ffplay -nodisp -autoexit audio/settle/mix.flac`。V2 的四份成品均已分别通过 FFplay 实际播放至 SDL 软件声卡，并回读有效采样；仍缺少对材料身份的真人听辨。[总混回放](evidence/v2/play-mix.json) · [触地回放](evidence/v2/play-contact.json) · [共鸣回放](evidence/v2/play-resonance.json) · [滚擦回放](evidence/v2/play-friction.json) · [冻结时源码指纹](evidence/v2/source.sha256)
