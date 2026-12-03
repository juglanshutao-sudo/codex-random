# 刷痕声谱 · Brush Contact

**交付 V3** · [已审源码 da3cba28](https://github.com/juglanshutao-sudo/codex-random/tree/da3cba28bd1df39b6ceb5c242d3016c9e3eea53b/brush-contact--cc15d0bdd0--p16) · [p13 复验](../_lab/batches/20261202-cc15d0bdd0/reviews/P16/p13-final.md) · [批次展册](../_lab/batches/20261202-cc15d0bdd0/README.md)

用两支鼓刷写一首连续的摩擦乐曲。时间、鼓面位置和指压都能入谱。相同路线反向扫过时，钢丝迎着刷毛展开方向运动，产生不同的高频比例。两只手可以交错、各自收起或留在原地。

**打开作品**　[《潮汐表》立体声 WAV](demo/performance.wav) · [可编辑原谱](scores/tide-table.json) · [动作轨迹 CSV](demo/trajectory.csv) · [读谱图](evidence/tide-table.png)

![《潮汐表》的四段双手轨迹、振幅和频谱](evidence/tide-table.png)

## 从这 13 秒开始

《潮汐表》有 24 拍，速度 108 BPM。开头是左手横卧的椭圆，右手在长线尾部作短促应答。3.33 秒后左手线条交叉，右手转入错位短扫。7.12 至 7.60 秒，左手跨越鼓面返回，压力降为零，构成全曲最明确的换气。9.52 秒附近右手连续折返，末段仅留一条逐渐收细的长弧。

图中蓝绿色表示左手，赭红表示右手，线宽随压力改变。空心菱形标出每次动作首次达到峰压的位置。上方四张图按等时长分段，灰线是空中位移。下方两轨来自成品 WAV 的双声道平均值，依次是振幅和短时功率谱。

## 渲染与试听

从本目录运行。Python 3.10+，依赖列在 [requirements.txt](requirements.txt)。音频播放器使用 FFmpeg 附带的 `ffplay`，渲染本身可以离线完成。

```bash
python -m pip install -r requirements.txt
python brush.py scores/tide-table.json --out take-01
python audition.py take-01/performance.wav
python brush.py take-01 --material vellum --out skin-take
python audition.py skin-take/performance.wav
python brush.py take-01 --out replay
python plate.py replay replay.png
python check.py
```

渲染器向新的目录一次性交付三个文件。已存在的目录会触发可读错误，可改用另一个名字。将导出目录作为输入会重新读取其中的 `score.json`，导出包可独立传给合作者。WAV 为 24 kHz、双声道、16 位 PCM。CSV 每 10 毫秒记录一次轨迹，并补入谱中所有控制点和终点。列含时间、位置、压力、两个速度分量、速度大小及运动方向在刷毛轴上的投影。末列 `score_point` 给出从 0 起算的谱点序号，普通采样行为空。相同时刻只写一行，以原谱点为准。没有动作的时间由全曲长度和各动作的起止时间确定。图版可在需要时从导出包再生成。

## 听辨短句《探水》

播放这一条 13 秒的 WAV，保持播放器音量固定。三对 A/B 都来自同一段 1.8 秒的左手乐句。开头横扫，在第 0.37 秒开始急折返，0.80–1.04 秒抬刷回位，之后再接触。听每一对时，先记下判断，再打开答案表。[听辨 WAV](listening/pairs.wav) · [逐项时间索引](listening/index.csv) · [答案表](listening/key.csv) · [短句谱](scores/soundings.json)

| 对照 | A 起点 | B 起点 | 复听时留意 |
|---|---:|---:|---|
| ① | 0.00 秒 | 2.10 秒 | 哪个版本在折返后出现更亮的摩擦声？ |
| ② | 4.55 秒 | 6.65 秒 | 哪个版本触面较轻？空中复位是否仍在同一拍？ |
| ③ | 9.10 秒 | 11.20 秒 | 哪个表面的高频成分较少，重新落刷后是否仍能区分？ |

三对分别只翻转刷毛朝向、将全句压力乘 0.5、或更换鼓面材质。种子、动作位置、速度和后级增益固定，六个片段按原始 PCM 拼接。题目之间留 0.65 秒空白，同题 A/B 间隔 0.30 秒。`index.csv` 的 `land_s` 是刷头开始从零压力重新加压的边界。分别从谱点推导急折返、离面、落刷三个时刻。`cue_points` 指向原谱动作与对应的点序号，可随创作调整。

```bash
python compare.py --out my-listening-set
python audition.py my-listening-set/pairs.wav
python brush.py scores/soundings.json --fan reversed --out reversed-take
```

## 写自己的动作

复制原谱，保留 `format` 为 `brush-contact/1`。每条动作有唯一的 `id`、手别 `L` 或 `R`、起拍 `at`，以及一组 `[相对拍, x, y, 压力]`。下面这条线先向右扫，收起刷头，从空中向左复位，再次接触。

```json
{"id":"return-study","hand":"L","at":0,"points":[
  [0,-0.7,0,0.2],[0.8,0.65,0.2,0.8],[1,0.7,0.2,0],
  [1.4,-0.7,0,0],[2,0.35,0.2,0.6]
]}
```

- `x`、`y` 各在 −1 到 1 之间。相邻位置相同表示停驻，摩擦力随速度归零。相邻两个压力都为零时，中间整段严格静音，即使位置仍在变化。
- 位置和压力使用形状保持三次插值。两个端点之间的拍数控制速度。增加一个转折点，能在同一次接触中改变刷向。将同一只手的动作按起拍排列，左右手可以重叠。
- `chalk` 是明亮粗粝的涂层音色，`vellum` 是暗而柔的虚构皮面音色。它们改变激励频带、低频共鸣、表面纹距。位置决定可重复经过的颗粒，压力同时改变音量和频谱。默认展开轴指向鼓面右上方。设置全谱 `"fan":"reversed"` 或传入 `--fan reversed`，会让刷毛转向相反一侧，笔尖路线、压力和声像仍沿原谱。
- `--seed 531` 更换细粒排列，`--bpm 90` 拉宽整首曲子的拍间距。命令行改动会写入导出乐谱。相同运行环境和相同输入可重放到字节一致。每条动作最长 12 秒，全曲最长 90 秒。

## 验收与阶段记录

负责人为批次 20261202-cc15d0bdd0 的 P16 独立创作者 `/root/p16`。核心难点是同速往返保留可辨差异，同时让抬刷无余响，并维持左右手长短句的时间关系。

| 阶段 | 目标、实做与结果 | 当时留下的问题 |
|---|---|---|
| V0 | 一秒恒速探针固定种子和原始激励。平坦噪声的两向质心都是 6021.4 Hz。加入两频带的有向混合后变为 4436.7 / 1580.8 Hz。抬起时 RMS 为 0。可运行 `python experiments/v0.py` 复核。[原始输出](evidence/v0.json) | 仅单向匀速实验，还无法写实际乐句。 |
| V1 | 写入双手曲线、方向投影、空间纹理、压力频谱、两种材质、可重开导出包和原创曲。对单变量探针和全曲做了真实渲染、重新导入、双版本播放器回放与波形检查。[全量测量](evidence/v1-measurements.json) | 实际音响下的听感、钢丝与真实鼓面的接近程度仍需外部试听。转头、点击和离面反弹也有进一步表达空间。 |
| V2 | 复现独立评审中 8 ms 短扫只有一条零压力记录的缺陷，改为常规采样与原谱控制点取并集，图版对跨栏线段插值截取。0.250 / 0.253 / 0.258 秒现有三个谱点，压力为 0 / 0.9 / 0。长线中一个 5 ms 抬刷的起止点也进入轨迹，区间含两端的 121 帧全部为零。原曲 WAV 哈希相同。[复现短谱](experiments/flick.json) · [修复后图版](evidence/flick.png) · [实测](evidence/v2-measurements.json) | 当时仍需手工拼接音频做固定增益 A/B。 |
| V3 | 写作《探水》，引入可谱写的刷毛朝向与三组单变量对照。测试重新独立渲染四种输入，对拼接带的六个切片逐样本核对，三组都有完全一致的空行程。原朝向的去程 / 首次折返频谱质心为 5384 / 1025 Hz；翻转后为 1047 / 4979 Hz。[频谱与回归](evidence/v3-measurements.json) · [实时回放](evidence/playback-pairs.json) | 扬声器或耳机中的主观辨识率、真实钢丝刷音色仍待听众验证。 |

`check.py` 在新临时目录渲染。对同长度、同压力水平线，去程/回程功率谱质心分别为 5078.8 / 1018.9 Hz。相同去程轻压时为 3392.9 Hz，换成皮面为 1887.5 Hz。速度变为五分之一时，RMS 从 0.242 降至 0.080。静止加压、零压移动、原谱的空中复位都经逐样本检查。测试还覆核跨目录的 WAV、CSV、乐谱字节、换种子后固定的轨迹、无效拍点和输出冲突。

作者用 ffplay 实时完整播放了两种材质的导出，SDL 输出捕获逐字节包含 320000 帧原始 PCM。当前运行环境没有物理音频设备，播放记录反映播放器交付的数据。使用上方试听命令可在有声设备听辨两版。在无声环境可使用 `python audition.py take-01/performance.wav --capture` 复核回放链路。[涂层回放](evidence/playback-chalk.json) · [皮面回放](evidence/playback-vellum.json) · [V3 重开原曲后回放](evidence/playback-v3-main.json)

## 三项参照

以下公开资料于 2026-12-03 查阅，借鉴的是动作表达、实验方法和演奏层次。谱面、音频和图版均为本项目生成，无第三方采样或图像。

| 参照 | 看到的具体做法 | 从起点到本版的差距 |
|---|---|---|
| [Anthony Stanislavski，《Phrasing and Freedom with Brushes》试读](https://hudsonmusic.com/wp-content/uploads/Phrasing-Freedom-with-Brushes-SAMPLE.pdf) | “Brush Diagrams”用箭头区分扫程方向和距离，另以八字、圆形表示左右手连续动作。 | V0 只有正反标签。V1 的谱图画出两手路径、箭头和压力线宽。V2 连 8 毫秒短扫的接触峰及去向也可在 CSV 与图版中复核。仍缺适合鼓手照谱演奏的五线谱与手法符号。 |
| [Agarwal 等，MIT McDermott Lab 的接触声实验](https://mcdermottlab.mit.edu/scraping_rolling.html) | 第二组实验包含听者猜动作的往返、圆圈与多次短扫，第一组把完整模型与移除正压力等对照并列。 | V0 仅比较两频带。V1 控制方向、速度、压力、材质做同种子实验，并合成空间颗粒复访。V3 提供固定增益的单变量 A/B 短句与独立答案表，尚无真实鼓刷录音配对或盲听辨识率。 |
| [Soniccouture，Moonkits 详细规格](https://www.soniccouture.com/en/g63-moonkits/in-detail/) | 军鼓区分长短刮奏、刷毛反弹及随速度同步的演奏循环，并提供多层力度与防重复机制。 | V0 对每个方向只给一秒噪声。V1 可按拍写长线、短梭和快速折返，并可独立改种子。点刷反弹、响弦开闭和真实力度采样层仍未实现。 |

代码、原谱、证据目录相互独立。入口在 [brush.py](brush.py)，回放在 [audition.py](audition.py)，验证在 [check.py](check.py)，读谱图生成器在 [plate.py](plate.py)。依赖按各自许可提供，NumPy 和 SciPy 使用 BSD 许可，Matplotlib 使用其 PSF 衍生许可，Pillow 使用 MIT-CMU 许可。三个参照的材料归原作者或出版方所有。
