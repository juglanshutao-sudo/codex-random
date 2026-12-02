# Cadence Ribbon · 相位带

三首为耳机或双声道音箱写的室内电子小品，共 **1 分 50.4 秒**。先听《线轴》的前四次敲击。两根木条同时落下，渐渐成了彼此的回声，到末尾又像同一只手落下。后两首把这种错位分别放进低音和钟声里。

| 全长试听 · 种子 17 | 聆听线索 | 回到同一拍 | 逐拍乐谱 |
|---|---|---:|---|
| [I · Bobbin / 线轴，31 秒](listen/bobbin.mp3) | 左边的短木音保持匀速。右边从同音分开，第二段开始偶尔跳高八度，音板每四拍托住一次。 | 29.0 秒 | [CSV](listen/bobbin.csv) |
| [II · Undertow / 底流，36.7 秒](listen/undertow.mp3) | 追踪两端的低音与拨弦，中间的簧管形成慢线条。在第三段听降 B 到 A 的收缩。 | 34.0 秒 | [CSV](listen/undertow.csv) |
| [III · Afterlight / 余光，42.7 秒](listen/afterlight.mp3) | 左边的钟隔拍响起，高处的回应先留出大片空白，然后补齐 D、A、E、F。最后的 D 和 A 有最长的衰减。 | 39.0 秒 | [CSV](listen/afterlight.csv) |

## 自己渲染

需要 Python 3.10+、NumPy。用支持 MP3 的播放器直接打开上面的文件即可试听，无需安装。生成无损原版可以运行：

```sh
python -m pip install -r requirements.txt
python cadence.py list
python cadence.py render bobbin --out takes/bobbin
python cadence.py render undertow --seed 28 --seconds 24 --out takes/short-undertow
ffplay -nodisp -autoexit takes/short-undertow/audio.wav
```

`--seconds` 决定从开头到最后同拍的秒数，范围为 12–60。乐章会再留出 2.0、2.7 或 3.7 秒余响。较短的版本会让拨弦、蓄音互相覆盖。可用种子 0–4294967295 调整每一下的力度、声像和明亮度。音高和拍序由乐谱确定。输出目录要用新名字，便于保留不同演奏。

每个演奏目录包含音频、乐谱、参数与校验收据。

- **audio.wav** 为 44,100 Hz 双声道 16-bit PCM 母带。
- **beats.csv** 按起音顺序记录声部、音高（MIDI 60 为中央 C）、声部自己的拍号、最大相位偏移、力度、泛音明亮度与左右位置。首列 `frame` 从零计，为该音包络起点。一次摇铃开启包络后，能量峰值会稍晚出现。行内的 `gain` 是总线归一化前的增益。
- **score.json** 存放种子、声部设置、整体增益、实际帧数和 PCM 数据的 SHA-256。哈希针对 WAV 音频数据。MP3 给即时试听使用，播放器在定位或显示片长时可能受编码延迟影响，样本级核对用 WAV。

- **receipt.json** 记录 WAV 文件、CSV 与参数清单各自的 SHA-256。长期保留演奏时，把收据另存一份，可以复核文件交接。

## 拍子怎样错开

设乐章有 N 个拍间隔，u 是从 0 到 1 的归一化时间。每个声部累计的拍数为 **Nu + d sin²(πu)**。d 的正负决定谁向前赶、谁向后落。函数在两个端点都有相同的相位和瞬时速度。中点速度同样相等，相位却可以相差几个拍子。第一首的右手至多提前约 716 毫秒。第二首最快的声部提前约 1.53 秒，最低的声部同时可落后约 0.93 秒。第三首用休止符遮去部分脉冲，让听者先找到音色，再找到拍。

`clockwork.py` 找到连续相位的整数交点，最后一步才四舍五入到 PCM 帧。三个手写乐章在 `score.py`，振荡器、音色包络、立体声及房间早期反射在 `cadence.py`。音高与时钟分开，因此起音一致也可以合成一个和弦。

## 参照与取舍

2026-12-01 查阅以下作品说明与乐谱分析。没有使用其录音、旋律或采样。

- Steve Reich 说明两位演奏者怎样从齐奏开始逐渐错开一个音。第一首据此安排足够清楚的重复短句。软件渲染可把每次复位定位到一帧，但无法表现现场演奏者追拍的手感。[《Piano Phase》作曲家说明，Boosey & Hawkes](https://www.boosey.com/pages/cr/catalogue/cat_detail?langid=1&musicid=102359)
- Julie Nemire 在第 30–32 段分析 Nancarrow 第 21 号练习曲，区分速度曲线相交和同材料真正会合。我们把终点共同起音写进乐谱和逐拍表，声部与结构规模比原作小。[《Convergence Points in Conlon Nancarrow’s Tempo Canons》](https://mtosmt.org/issues/mto.14.20.1/mto.14.20.1.nemire.html)
- Larry Polansky 的唱片说明讲解了 James Tenney 如何让一个个声部淡入、淡出，组成连续听觉过程。《余光》借用交接听觉重心的思路，由离散音高承担，末尾自然收束。[《For Ann (rising)》唱片说明，Artifact Recordings](https://artifactrecordings.bandcamp.com/track/for-ann-rising)

## 版本与复核

**V0 · 时钟。** 先用 16 秒、32 拍检验可逆性和取整。第 16 拍相差 734.512 毫秒，第 32 拍同落第 705600 帧。独立的不等式检查涵盖 8、23.5、180 秒和三种正负偏移；这些是数学边界实验，成品限定为 12–60 秒。[原始数据](evidence/v0-clock.json)

**V1 · 成套演奏。** 写完三份乐谱、六种音色和立体声混音，导出完整试听版与逐拍表。母带分别包含 147、93、68 次起音。FFmpeg 7.1.5 的 EBU R128 测得三个母带为 −17.1、−14.9、−14.0 LUFS，真峰值均为 −1.5 dBTP。三个最终起音分别在第 1278900、1499400 和 1719900 帧。相同运行环境重渲同一种子得到逐字节一致的 WAV 和 CSV，改变种子会改变波形。[PCM 读回实测](evidence/v1-audio.json) · [FFmpeg 原始摘要](evidence/v1-loudness.txt)

运行以下命令可复查逐个起音、PCM 哈希、静音尾部和异常输入。复核脚本不导入合成器：

```sh
python -m unittest discover -s tests
PYTHONPATH=. python tests/spike.py
for movement in bobbin undertow afterlight; do
  python cadence.py render "$movement" --out "reference/$movement"
done
python tests/audit.py reference/bobbin reference/undertow reference/afterlight
```

播放实验使用 Chromium 156 的原生媒体元素与 Web Audio。对三份 WAV 与三份 MP3 分别真实播放、暂停、从中点继续、跳到终止拍前并播放至结束，在三个位置读取非零信号。当前机器没有物理音频设备，实验不评估房间听音或人的听觉偏好。如果本机有 Playwright 与 Chromium，可以运行 `python tests/playback.py reference --chromium /path/to/chromium`。渲染已经在 Python 3.12.14、NumPy 2.3.5 下核对；其他数学库版本可能改变末位取整。[六次播放记录](evidence/v1-player.json)

代码、原创曲谱和生成音频均按 [CC0 1.0](LICENSE) 提供。没有外部音源；NumPy、FFmpeg、Chromium 与 Playwright 保留各自许可。


### V2 · 校验一次交接

独立复听核对了三份母带、MP3 和终止拍，并用播放器磁盘音频设备回读到波形。评审记录保留了声音输出设备与尾部截断的具体限制。[独立复听](docs/reviews/P12-media.md)

`verify.py` 只需 Python 标准库。先核对三份文件的完整字节，再读取 WAV 容器、实际 PCM、参数清单和逐拍表，逐行投影拍号的半采样边界。行数、声部、乐器、终止拍、时间、音高和增益均有交叉检查。若三份文件和旁边的收据一同被换掉，本地一致性检查只能确认新的文件组。与独立保留的原始收据比对可以识别这样的替换。下面的示例使用本仓库留存的种子 17 默认演奏收据，适用于本次记录的 Python/NumPy 环境；自选渲染应保留它自己的收据。

```sh
python cadence.py render bobbin --out receipt-demo
python -O verify.py receipt-demo --receipt evidence/receipts/bobbin.json
python -m unittest discover -s tests -p test_receipt.py -v
```

三个默认演奏均通过。修改 WAV、CSV 或清单中的一个字节均被拒绝。把一个事件平移六帧，更新行内秒数并重写本地收据，独立算法仍能发现其拍号与采样点不符。另一个对照修改了种子标签并重写本地收据，外存原始收据正确报出清单被换。V1 的音频和试听文件沿用原始字节。[三份读回报告](evidence/v2-verification.json)

### V3 · 同一组音，听两种时间

先播放《线轴》的两份无损录音，各听前四下，再把两份都定位到 12 秒，听到 16 秒。等速版里两根木条的敲击大多叠在一起；相位版里右边的音先钻出来，落在左边的空隙里。再听 28–31 秒，两份演奏都在第 29 秒汇入同一组八度音。

| 全长无损试听，两份都是 31 秒 | 第 32 拍的右手 | 左手与音板 |
|---|---:|---:|
| [连续漂移版](listen/study/bobbin-phase.flac) | 13.7883 秒 | 14.5000 秒 |
| [等速参照版](listen/study/bobbin-straight.flac) | 14.5000 秒 | 14.5000 秒 |

两份录音共享每一次敲击的音高、种子、力度、声像、音色、余响和总线增益。只有起音时刻随时钟变化。[两种时间的逐音对照表](listen/study/bobbin-cues.csv)

任何乐章都能导出完整对照版和三个独立立体声声部。下面用第二首做练习，在音频工作站里从 0 秒对齐两个版本，轮流独奏同一段。要单听最明显的提前量，请打开 `stems/wake.wav`，将它与 `stems/breath.wav` 叠加，再加入 `stems/keel.wav`。第 24 拍分别在约 15.499、17.000、17.921 秒，最终都在第 34 秒落下。

```sh
python cadence.py render undertow --out undertow-take
python practice.py undertow-take --receipt evidence/receipts/undertow.json --out undertow-practice
python tests/compare.py undertow-practice
ffplay -nodisp -autoexit undertow-practice/straight.wav
```

输出有 `phase.wav`、`straight.wav`、三个等长的 `stems/*.wav`、`cues.csv` 与 `edition.json`。所有文件共用同一采样零点和 44,100 Hz 双声道格式，可以原样叠加。程序先验证来源收据，再按原始乐谱重新合成并与原 PCM 的哈希逐字节核对。最后按五份音频中所需的最小安全增益等比例缩放，保留房间反射。导出 60 秒版本需要约 270 MB 临时磁盘空间，完成后自动清理中间声场。

三个默认乐章的头 100 毫秒和终止拍后 0.90–1.05 秒，两份合奏逐样本相同。中点前后各半秒，差值的 RMS 分别为 2948、6206、4431 个 16-bit 量化单位。三个单独量化的声部相加，与同增益合奏最多相差一个量化单位。默认演奏的逐音位移和三个时间窗口都可从独立读回记录检查。[逐乐章测量](evidence/v3-comparison.json)

用 FFmpeg 解码两份公开 FLAC，得到的 1,367,100 帧均与各自练习版 WAV 逐字节一致。另用 ffplay 按正常速度播放两份 FLAC，并回读 SDL 磁盘音频输出；扣去设备启动的 2048 帧后，两次都逐帧匹配到源文件最后 1084 帧之前。剩余样本全为零，两个播放器均正常退出。[真实软件播放记录](evidence/v3-player.json)
