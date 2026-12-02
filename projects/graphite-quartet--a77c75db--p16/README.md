# 铅笔四重奏 · 折一张空白

[播放完整作品（FLAC，立体声，1 分钟）](media/graphite-quartet.flac) · [打开动作总谱](media/action-score.svg) · [分章索引](media/chapters.tsv) · [同段分轨试听](evidence/ear-map.flac)

一支 HB 在页边试写，折回时手腕停了一瞬。2H 从右边把弯折接成眼形，B 添上小方格。厚软的 6B 最晚落笔，往复铺出横向的灰面。四人最密的时候，原先那一笔几乎埋在底下。最后三支撤开，HB 又沿着第一页留下的方向划了一遍。

建议第一次直接听录音。在 0:50 附近留意四个人同时用力的瞬间。第二次展开总谱，左页的圆点是下笔，虚线是笔尖在两次触纸之间的移位。右页从左往右读，色带高度是用力大小，每行空白的长度就是那支笔腾空的时间。

![纸上轨迹与四声部时值总谱](media/action-score.png)

| 时间 | 乐章 | 寻声位置 |
| --- | --- | --- |
| 0:00–0:12 | I 试页 | 左侧 HB 的长笔从 2.54 秒开始，约 3.94 秒折回。两笔之间保留纸面的空白。 |
| 0:12–0:25 | II 对折 | 13.28–13.92 秒，右侧的第一道细弧与左侧 HB 首次相叠。18.23–19.92 秒，再听两声部长达 1.69 秒的交叠。 |
| 0:25–0:40 | III 方格里的喘息 | 25.22 秒 B 先于其余两支落下，以短台阶和较钝的方角重排节奏。 |
| 0:40–1:00 | IV 合缝 | 40.20 秒出现柔软的长排线。49.93–51.37 秒四支持续相叠。56.85 秒最后一笔开始，59.20 秒离纸。 |

四章分别有 7、15、22、28 笔。每章各声部同时触纸的时间依次为 7.14、3.55、2.77、3.38 秒。把 [播放器 CUE 文件](media/chapters.cue) 与 FLAC 放在同一目录，可以在支持 CUE 的播放器中按乐章跳转。

## 直接播放与重新合成

播放已有录音只需要支持 FLAC 的播放器。重新合成需要 Python 3.12、NumPy、SciPy 和带 FLAC 编解码器的 FFmpeg。验证环境为 Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0、FFmpeg 7.1.5。所有命令从项目根目录运行。

```sh
ffplay -nodisp -autoexit media/graphite-quartet.flac
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python render.py --out build/master --wav
python checks.py --out build/controls
python audition.py --media build/master --out build/listening
python verify.py
python test_render.py
```

第一条命令适用于装有 ffplay 的环境。第四行安装 Python 依赖，FFmpeg 由系统软件包提供。完整渲染会写出 32 kHz、16 位双声道 WAV、FLAC、CUE、逐章 TSV、SVG 和峰值报告。只需取得同一无损 WAV 时，也可以直接解码。

```sh
ffmpeg -i media/graphite-quartet.flac -c:a pcm_s16le graphite-quartet.wav
```

## 改演

[乐谱](score/strokes.tsv) 每一行指定一笔。第 II 章的 2H 在章内第 1.28 秒落下，用 0.64 秒写完 `comma`。起点在纸面的 (57, 29) 毫米，横向缩放 0.93，纵向缩放 1.00，压力乘 0.88。[母题与乐章](score/work.json) 给出每个母题的 [笔内时间比例，横坐标，纵坐标，压力] 控制点。修改起笔时刻或长度可重新安排应答，改变缩放系数的符号会镜写笔迹。绝对压力应在 0 至 1 内，各位演奏者在同一时间只能写一笔。

```sh
mkdir -p build
cp -r score build/my-score
# 编辑 build/my-score/strokes.tsv 或 work.json
python render.py --score build/my-score --seed 1881 --out build/alternate --wav
```

默认种子 2591 决定整张纸的微观表面，同一位置始终读到同一纹理。换种子会更换纤维图样，谱上的动作和时值仍由文本决定。`audition.py`、`checks.py` 与 `verify.py` 专用于发行谱的固定窗口和验收条件。

## 笔尖如何发声

[合成实现](graphite.py) 以 400 Hz 计算位置、压力、速度和邻近 25 ms 的方向变化，再插值到 32 kHz。四个方向、四种间距的纸纤维高度表由种子生成。笔尖以实际坐标读纸纹，速度越快，同一纹理转为越密的时间变化。笔杆频带和粗糙度区分四支笔。HB 偏左，2H 偏右，B 与 6B 分占中央两侧；水平笔位还会轻微改变声像。

压力控制摩擦振幅。下笔带一小段衰减木质触击，折返时笔杆卸力，角度包络驱动短而干的擦粒。每笔头尾取 12 ms 余弦窗，空中移动期间合成器不激发声音。全曲只用一个母带增益，空白处保持数字零。音色为创作性的简化模型，铅芯代号用来区分声部，参数未按实物铅笔校准。

## 小样、配平与复核

- **V0 · 纸纹。** 先规定抬笔、压力倍率、变速亮度、折返、换纸与复现阈值。直线对照通过，折返开关峰差只有 0.00104，促成后续的笔杆卸力声。[小样约定](evidence/V0.md) · [初测数据](evidence/v0-probe.json)
- **V1 · 四章。** 加入局部转向激励，开关峰差达到 0.32485。固定压力时把时值由 2.4 秒缩为 0.6 秒，谱重心从 489.11 升至 804.59 Hz。单改压力时，RMS 放大 3.00 倍，谱重心均为 672.70 Hz。72 道轨迹编成四章。[八段对照音频](evidence/control-strip.wav) · [各条件数据及起始秒数](evidence/controls.json)
- **V2 · 配平。** 在固定四重奏窗口收低 6B、略提 2H。四支笔的 RMS 极差从 11.78 dB 降到 8.50 dB，达到事先设定的 9 dB 上限。分轨加和与已交付母带相差至多一个 16 位量化单位。[配平记录](evidence/V2.md) · [同段五次试听](evidence/ear-map.flac) · [听辨记录页](evidence/listening.md)
- **发行复验。** `python verify.py` 在临时目录里从原谱重建完整 WAV 与 FLAC，核对预存母带 PCM、图谱、索引与两个试听条带。已核对左右声道、72 笔、四章重叠时长及 12.27 秒全员离纸时的逐样本零值。各章峰值、RMS、谱重心、3–12 kHz 能量占比见报告。[实际运行输出](evidence/verification.txt) · [母带数据](media/master.json)

## 实读参照

2026-12-01 阅读了以下原始研究和唱片说明，分别作用于手势映射、抬笔处理和整部作品的结构。作品中的素材均为原创。

1. Thoret 等，《From Sound to Shape》，2014，第 985–986 页及讨论。作者用变速读取噪声表或随速度移动的低通截止频率生成摩擦声，实验中保持压力恒定。他们发现相近形状容易混淆。本作选择让笔尖读取固定纸面的纹理，另设恒压对照。总谱用来协助辨认接触与折返，尚无证据证明听者能听出每个形状。[论文 PDF](https://kronland.fr/wp-content/uploads/2015/05/2014_JEP_Thoret_et_al.pdf)
2. Danna 等，《“Let Me Hear Your Handwriting!”》，2015，Experiment 1 的听觉化策略和 Experiment 2。作者将压力映射到音量，并把抬笔的时长留作静默。本文保留这一可辨线索，以整首统一增益保留各人的强弱；四个声部的重叠也意味着单人抬笔常被别人遮住。原文使用采集的笔迹并招募听者，本作采用原创谱与可复听样本。[全文](https://pmc.ncbi.nlm.nih.gov/articles/PMC4470513/)
3. Nicolas Collins 为 Alvin Lucier《I am sitting in a room》撰写的 1990 年唱片说明，尤其是唱片中 32 遍朗读由语音转成房间共振的段落。重复让听者在声音逐渐改变时还能追踪原有节奏。这里让同一折线先独奏、后被三人包围，最后单独返回。本作以并行笔迹与留白推进，空间仅通过固定桌面声像建构。[唱片原说明](https://www.dramonline.org/albums/alvin-lucier-i-am-sitting-in-a-room/notes)

## 素材与许可

文字、时值动作谱、纸纹、声音、图谱均由本项目创作，无外采录音、字体文件或第三方图像。代码采用 MIT；作品录音、谱面、图像和文字采用 CC BY 4.0，署名“铅笔四重奏 · Fold a Blank Sheet”。NumPy、SciPy 与 FFmpeg 由使用者独立安装，沿用其上游许可。[许可说明](LICENSE)

## 改演谱的静默与问答

每章可以只写问答、只留休止，或让有轨迹的笔以零压力在空中移动。声部名单按谱面出场记录。全员同时触纸的时长按各支笔**压力均大于零**的样本计数；无声部或从未同时触纸的章节，该时长为 0。发行谱中 1、2、3、4 支笔逐章合奏的约束由 `verify.py` 验收，改演谱可自由安排声部。

若全作没有信号，母带增益取 1，FLAC 和 WAV 每个样本均为 0，线性峰值 `peak_pcm` 为 0。某声道或某章在数字静默时，dBFS 无有限值，报告以 JSON `null` 表示。单声道分析谱总能量为零时，谱重心和频带占比也记作 `null`。

`python test_render.py` 从命令行入口渲染全零压力谱、全休止谱（含 0.125 秒短章）与无重叠双声部问答，严格解析报告，解码验证交付音频，并按谱独立推导第二章的首次和后续重叠窗口。[修订前回归](evidence/review-before.txt) · [修订后结果](evidence/review-after.txt)

[独立审查、修订及可复现的验收记录](reviews/README.md)
