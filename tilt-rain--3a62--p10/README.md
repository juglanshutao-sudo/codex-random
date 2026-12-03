# 倒雨三章 · What the Hand Leaves

一根封口木筒，七十二颗砂粒，一只改变倾角的手。先听右端的石群一点点聚拢；中段，手比砂快，刚松开的石子还没抵达另一头就被召回；最后一次翻转后，安静里又滑出一小撮余砂。

直接打开 **[57 秒立体声组曲](demo/suite.flac)**，跟读 [动作与碰撞图谱](demo/listening-score.png)。从 0–18 秒《探底》、18–37 秒《折返》到 37–57 秒《留白》，三章分别有 1,152、4,223、1,213 次接触。最后一章在 43–50 秒留下静默；约 51 秒，少数颗粒越过左端附近的挡片，再也没有落到右端盖。

## 演奏与改谱

Python 3.10+、NumPy、SciPy、Pillow；生成或解码 FLAC 还需可执行程序 ffmpeg。重绘带中文字的动作图谱时，Linux 需安装 Noto Sans CJK 正常与粗体（Debian 包名 `fonts-noto-cjk`）；随附 PNG 可直接查看。已验证的环境见下方记录。从本项目目录运行，输出目录的上级目录须已存在。每次演奏使用一个新目录，重放使用一个新文件名。

```sh
python tube.py perform score.json my-take
python tube.py replay my-take/contacts.tsv my-replay.wav
python tests/check.py
```

复制 [score.json](score.json) 为 my-score.json，用文本编辑器把 [51.2,12] 改成 [51.2,30] 再执行 `python tube.py perform my-score.json my-variation`。听 50–54 秒的小石群如何扩大。每一点为 [秒,角度]，以线性插值相连。正倾角朝向右端盖，负倾角朝向左端盖。每次重演沿用 seed，可单独改动手势。duration 可取 0.1–180 秒，grains 可取 1–128，倾角范围为 ±90°，第一点在 0 秒，最后一点等于 duration。错误的时间次序会输出 `gesture requires increasing times and angles within ±90°` 并返回 2。选择 `--format wav` 可演奏为 WAV。

## 一次接触留下什么

模拟器以 240 Hz 推进位置和速度；倾角提供轴向重力分量，每颗砂有自己的滑动阈值、损耗和驻留时间。跨过挡片后按步内相交比例给碰撞定位；有些颗粒擦过，有些短暂停住。翻转沿用原位置、速度及未结束的驻留。端盖吸收向外运动。模型忽略颗粒互撞、筒身扭转、长轴以外的运动及真实针刺几何。

[contacts.tsv](demo/contacts.tsv) 第一行提供版本、采样率、帧数、种子和颗粒数，随后是列名与按时间排序的接触。sample 从 0 起，为 44,100 Hz 帧号。grain 为粒号，station 0 和 16 为端盖，中间 1–15 为挡片，direction 的 ±1 对应右/左，strength 为从冲击速度和质量导出的 1–65,535 强度刻度。短噪声、阻尼模态及两只虚拟近讲麦克风的相对增益/到达时间决定听感，最后加入四次弱反射与母线软饱和。

[来源及比较](REFERENCES.md)　·　[开发与核验记录](ITERATIONS.md)

## 在混音台上重走一次折返

把 [端盖](demo/stems/caps.flac) 与 [筒内挡片](demo/stems/baffles.flac) 从第 0 帧导入两个立体声轨，关闭播放器自动音量均衡。两轨各为 44.1 kHz / 24 位，均保留空间反射、尾音与作用于相同采样点的总线饱和增益。打开挡片独奏，约 27–31 秒可追踪中途来回的砂群；端盖在这些折返间安静。到 32.5–33.0 秒，右盖出现 21 次接触；33.0–33.5 秒再出现 51 次，随后两轨均退入停顿。

两轨推子保持 0 dB、均原位立体声播放，主输出乘 [mix.json](demo/stems/mix.json) 中的 sum_gain。本版为 2.0，即 **+6.0206 dB**。这个统一比例给相消时可能比总混更大的单轨留出余量。分轨以同一次总线传递增益分摊撞击，各自保留有意义的独奏电平；两轨相加并恢复统一增益可逐样本还原 16 位母带。量化取整余量计入挡片轨。新作请读该作的 mix.json。

```sh
python tube.py stems demo/contacts.tsv my-stems
python evidence/stem_check.py demo
python evidence/inspect_take.py demo
```

每次正常演奏都会同时生成 suite、stems、contacts.tsv、listening-score.png 与 score.json 快照。只要保留台账也能单独重建母带或分轨。title 与 movements 控制图谱标题与段界。可分别使用 [两秒双段谱](tests/fixtures/two-scenes.json) 和 [它的实际图谱](evidence/edited-score.png) 学习改谱。纯水平静止时，仍生成带时间轴、无碰撞记号的图谱。前述 12°→30° 编辑在原种子下让 50–54 秒的接触由 61 次增至 328 次。

## 9.8 秒的听觉对照

[四次同角折返](demo/memory/memory.flac) 只用一粒砂。四句间留 0.6 秒空隙；砂从筒长 38% 处起步。在每句的第 0.825 秒，将角度一致保持为 −65°。第 2、4 句在这一时刻人为把砂送回起点、速度与驻留清零。四句共用同一合成与母带增益，可在立体声场寻找第一下落点。

| 句的起点 | 此前手势 | 对照操作 | 转后第一下（全片时间 / 挡片号） |
|---|---|---|---|
| 0.0 秒 | 朝右 +65° | 保留余势 | 1.0687 秒 / 10 |
| 2.6 秒 | 朝右 +65° | 清零 | 3.5649 秒 / 6 |
| 5.2 秒 | 朝左 −65° | 保留余势 | 6.0469 秒 / 2 |
| 7.8 秒 | 朝左 −65° | 清零 | 8.7649 秒 / 6 |

四次落点都向左。每一对在转前的碰撞轨迹相同。对照使用同一粒号、种子、阈值、时长和未来角度，改变的是转折点的物理状态。结果适用于这份动作谱。[逐步观测](demo/memory/turns.json)　·　[完整短段台账](demo/memory/contacts.tsv)

```sh
python evidence/memory.py my-memory-study
```

[发布版本的独立验收与复验命令](ACCEPTANCE.md)
