# 留一个空孔

一张有七圈、198 个孔的虚拟声盘，一首 36.43 秒的立体声三段曲。声音创作者可以先听完整曲子，再把同一串 24 个孔挤成八簇，让原来的乐句换一种声音。整首音乐来自旋转孔盘和七个独立气门。马达加速时，所有正在响的声部一起上滑。

**直接听成品**　[三段曲 WAV](demo/triptych.wav)　·　[吹奏谱 SVG](demo/valves.svg)　·　[同心孔盘 SVG](demo/disc.svg)　·　[可重开的原谱](demo/score.json)。在支持普通 PCM WAV 的播放器中即可播放。两张图可以放大、打印。

| 入点 | 段落 | 听什么 |
|---|---|---|
| 0:00.00 | 一口气的五度 | 轴心低音先拉开一口长气。起音和回声隔半拍作答，24∶36 孔给出纯五度。后八拍马达微抬，把整句托起来。 |
| 0:11.43 | 把圆折三次 | 每组三拍保留相同的三个重音。前三拍交给等距轨，后三拍交给三连孔；反复三回，中间一次减速又追回。 |
| 0:21.43 | 留一个空孔 | 左右两股长气交接到一枚错位半度的孔。第十五、十六拍全体收气；马达越过休止，四个声部在末句依次收束。 |

## 先听，再看答案

播放 [8 秒匿名对照 WAV](demo/blind.wav)。A、B、C、D 各响 1.5 秒，中间留半秒落笔。在 [听记卡](demo/listener.tsv) 写下想跟着哼的音、哪两段最像、自己的把握程度，之后运行 `python aperture.py reveal demo` 揭晓。听记可以保留“分不清”，也可用另一个随机种子再试。各段使用每秒十转、统一气门和淡入淡出，稳态电平实测均约 −18.00 dBFS RMS。人的等响感仍随频率而变。

## 挪动一个孔，对听同一口气

先播放 [单孔 A/B 对听](examples/one-tick/pair.wav)。顺序为 **A、B、A、B**，从第 0、2、4、6 秒开始。A 保留第八组三连孔，B 将这组的第三孔顺时针挪半度。留意每圈接近结束时的短音，可记录能否区分两段。再打开 [单孔对位图](examples/one-tick/aperture.svg)：左侧在整圈上标出位置，右侧展开 682 格和 683 格，下方叠绘从这段 WAV 解码的声压，虚线为 B。

```sh
python aperture.py compare examples/triptych.json my-pair --ring fold --move 8 3 1
python aperture.py listen my-pair --pair
python aperture.py compare my-pair reopened-pair
python aperture.py render my-pair/after.json edited-album
```

命令里的组号与组内孔号从 **1** 数，最后一个整数是相对当前孔位的位移格数，正值顺时针，每格半度。由零格往回挪一格会跨缝到 719 格；若挪到另一孔上，命令会指出孔轨并保留原版。音频对听固定同一只气门、单声道、初始相位、十转/秒、管口开合时间与增益。完整乐段中的共用变速、声部声像和音色滤波可在重新编谱后听到。

示例两个版本的几何重复时间从 12.5 ms 变为 100 ms，最强谱峰均为 560 Hz。第八组第三孔的峰在每圈 4,800 帧中的位置从第 4,547 帧移到第 4,553 帧（从 0 数）；由于半度对应 6⅔ 帧，表中峰位取实际 PCM 样点。对听目录保存两份可单独演奏的原谱、试听 WAV、图版与 [孔位和测量记录](examples/one-tick/comparison.json)。交出这个目录即可用上面的第三条命令原样重开。

## 运行和改谱

离线渲染需要 Python 3.12、NumPy 和 SciPy。FFplay 为可选命令行播放器。已测试的库版本列在 [requirements.txt](requirements.txt)。从此项目目录运行以下命令，导出目录应使用新名称。

```sh
python -m pip install -r requirements.txt
python aperture.py render examples/triptych.json my-edition
python aperture.py listen my-edition
python aperture.py listen my-edition --movement 2
python aperture.py listen my-edition --blind
python aperture.py reveal my-edition
```

1. 复制 `examples/triptych.json` 到 `my-score.json`。在 `rings` 中找到 `home`，把 `"groups": 24, "offsets": [0]` 两个值分别改为 `8` 和 `[0,26,52]`，保留孔宽 4。总孔数仍为 24。原始谱中的 `fold` 已刻好这个孔型，可以先循原曲试听。
2. 在第一段 `gates` 中找到 `[0.5,0.65,"home",0.72,"tongue"]`（空格可不同），将 0.65 改成 0.85 拉长第一个回答。每行依次为起拍、时值（拍）、轨号、气压和奏法。拍从 0 数；同轨先闭后开，异轨可同时吹。四种奏法为 `tongue` 短吐、`pluck` 重起快衰、`hold` 平吹、`swell` 渐起。
3. 运行 `python aperture.py render my-score.json second-edition --seed 7`。打开两版 WAV、盘图和吹奏谱 A/B 比较。用导出的 `second-edition/score.json` 再次渲染即可重开。
4. 需要挪单孔时，用 `"move": [[7,2,1]]` 表示第八组、第三孔顺时针挪一格。组号和孔号从 0 数。`width` 是该轨所有孔的边缘到边缘宽度，单位为半度。每轨 `pan` 从 −1 到 1，`cutoff` 以 Hz 表示音色滤波上限。每组的起点均匀分配在一圈 720 格上，`groups` 必须整除 720。任意非均匀刻法可用单组和显式格位表示。
5. `motor` 的每对数是“本段拍数、每秒转数”。每两点间转速线性过渡，后一段的起速须接前一段的末速。改变 `bpm` 改变演奏时间，改变转速移动所有孔轨发出的频率。

每次输出包含混音 `triptych.wav`（48 kHz / 双声道 / PCM16）、带角度与孔宽的 `disc.svg`、逐段转速与吹气图 `valves.svg`、逐帧入点 `cues.tsv`、可再编辑的原谱 `score.json`，以及匿名声音 `blind.wav`、个人记录 `listener.tsv` 和答案 `key.tsv`。匿名片段取 `listening` 所列的轨，换 `--seed` 可重排次序。导出的谱面会保存自选种子，重开同一份导出即可复现顺序与匿名音频。

## 两个听得见的技术问题

**休止后，孔盘转到了哪里？** 每圈离散为 720 格。每孔按余弦窗开合，以每格 64 点的环形查找表作线性插值。对折线转速逐段求解析积分，再把每一个采样时刻代入同一个全曲相位。关气时马达继续转。各轨将孔压减去一圈均值，与气门包络相乘。制作母带时先以 192 kHz 计算，用 Kaiser 窗多相 FIR 滤波后抽取到 48 kHz，再作每轨二阶低通、等功率声像和全曲统一峰值定标。单音分块带足 FIR 前后样点，数拍长音也能持续渲染。以 32 倍过采样为参照，一组窄孔高速压力测试中，4 倍方案比直接取样的均方根误差低 **49.12 dB**。已知折线上的相位与独立梯形积分最大相差 **1.43 × 10⁻¹³ 圈以内**。

**吹到 24 个孔时，究竟是哪一种“频率”？** 十转每秒乘孔数，给出平均每秒吹过多少孔。先从孔心集合找最小可重合旋转，再从匿名 WAV 解码的稳态波形逐格移位，最后从一秒 PCM 取 FFT。几何重复与谱峰分别记录。这里是示例盘的测量值；揭晓前可跳过本表。

| 十转/秒，孔宽均为四格 | 平均孔通过率 | 完全重复时间 | 几何重复率 | 解码最强峰 |
|---|---:|---:|---:|---:|
| 24 孔等距 | 240 次/秒 | 4.167 ms | 240 Hz | 240 Hz |
| 36 孔等距 | 360 次/秒 | 2.778 ms | 360 Hz | 360 Hz |
| 8 组三连孔 | 240 次/秒 | 12.5 ms | 80 Hz | 560 Hz |
| 末组一孔挪半度 | 240 次/秒 | 100 ms | 10 Hz | 560 Hz |

三连孔录音移位 12.5 ms 后完全重合。错孔录音作相同移位时相对 RMS 差为 0.250，到 100 ms 才归零。谱峰相同的这两种声音，留给听者自行描述。这里的“完全重复”指稳态渲染与格点精度；人声、扬声器、流体压力或场地都未参与测量。[时间序列与频谱图](evidence/periods.png) · [完整数值](evidence/v1-checks.json)

## 为什么使用 Python 和离线谱

谱面、声压和图版共用一套整数孔位，便于逐次只编辑一个孔，再和先前导出的声音比对。NumPy 可把每个开孔的位置直接对应到采样时刻，SciPy 提供有抗混叠低通的多相抽取，WAV 与 SVG 在普通播放器和查看器中即可使用。作品支持 2–8 个孔轨、1–8 段、1–24 转/秒和最多 180 秒的总谱；当前气流只含角窗和管口音色滤波，不模拟湍流、实物喷口尺寸或大厅混响。盘图表现角度尺寸，径向厚度用于区分轨道，未按实物比例定标。

## 参照与素材

- **Harvard Natural Sciences Lecture Demonstrations** 提供了等距盘列、24∶36 的纯五度、同时吹奏多圈和另设八组三孔的实物演示。这里采用同孔数改分组的实验手势。网页对其实物记录的听感具有特定上下文，本谱组内的 0、26、52 格和 560 Hz 实测峰来自本项目。[Siren Discs](https://sciencedemonstrations.fas.harvard.edu/presentations/siren-discs)
- **Smithsonian** 的馆藏说明讲到旋转穿孔产生压力脉冲、计数转速和 Dove 乐器的独立阀门。这里把连续转动和独立气门用于复调演奏，盘图为根据谱面自行生成的图形。[The Acoustic Siren](https://amhistory.si.edu/science/sirens.htm)
- **University of Iowa** 的演示步骤让操作者把气流从一圈移到另一圈并听音高变化。匿名片段把这个动作固定为相同转速和可重播的时长，听记卡保留个体判断。[3C20.30 – Siren Disk – Seebeck Siren](https://instructional-resources.physics.uiowa.edu/3c2030-siren-disk-seebeck-siren)

上述均为公开网页，复核日期为 2026-12-03，引用范围为文字所述原理和教学手势。项目没有分发馆藏图、课堂录音或网页素材。编曲、孔位、声压模型、图版与录音由本批 P14 负责人原创生成；V0 周期专项探针由批次主代理提供，P14 复跑后用于对照。项目自身内容的再利用遵循所在仓库适用的许可。软件运行依赖 NumPy、SciPy（BSD-3-Clause），可选绘图依赖 Matplotlib（其项目许可证）。FFplay 随用户本机 FFmpeg 提供。

## 复核

```sh
python evidence/period_probe.py
python evidence/verify.py
# 安装 matplotlib==3.10.8 后可额外生成频谱与时域图
python evidence/verify.py --report my-checks.json --chart my-periods.png
```

V0 保存了 [四种孔列的原始结果](evidence/v0-periods.json)。V1 验证会通过命令行和临时目录测试坏谱报错、原位修正、保护已有听记、原谱重开并对比全部八个输出的 SHA-256。它还会核对真实 WAV 的逐段声道电平、气门休止、最早重复与谱峰，读取两张 SVG 并核对 198 枚扇缝。[预设验收口径](evidence/criteria.md) · [阶段记录与试听边界](evidence/stages.md)

V2 修复自选盲听种子的重开及损坏音频的报错。V3 新增单孔比较，复核跨零度挪孔、撤销已挪的孔、两个自选种子的音频/揭晓对应，以及重开后的播放器。查看 [V2 记录](evidence/v2/STAGE.md) 和 [V3 记录](evidence/v3/STAGE.md)，或运行以下命令。

```sh
python evidence/check_reopen.py
python evidence/check_pair.py --play
```

## 独立验收

独立重开自选种子的全部八个文件一致；一孔移动半度后重复时间从 12.5 ms 变为 100 ms，两段 PCM 的最强峰同为 560 Hz。 [复验记录与受审版本](../_lab/batches/20261202-b32bae84e856/reviews/P14/README.md)
