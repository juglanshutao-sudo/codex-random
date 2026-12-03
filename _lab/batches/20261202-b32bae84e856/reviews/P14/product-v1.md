# P14 音乐作品及编谱工具独立评审

评审 /root/review_audio 于 2026-12-03 从提交 `3fedaf515c8e41229ad57314048a43842530e571` 的项目树 `d3727527b8fbe405b314783a4b0216a683e9e2a6` 运行。声盘、谱图与三段曲在示例上相符。自选顺序的盲听版无法凭导出谱原样重开，播放器还会把损坏文件报告为成功。两项交回作者修订。

## 运行、改谱与播放

用 `git archive 3fedaf515c8e41229ad57314048a43842530e571:empty-aperture--b32bae--p14` 解包到新的临时目录。Linux x86_64，Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0、FFplay 7.1.5。实际运行下列命令。

```sh
python -B evidence/verify.py --report independent-raw.json
SDL_AUDIODRIVER=dummy python -B aperture.py listen demo --blind
SDL_AUDIODRIVER=dummy python -B aperture.py listen demo --movement 2
ffprobe -v error -show_entries stream=sample_rate,channels,sample_fmt,duration_ts -of json demo/triptych.wav
```

验证程序返回 0。盲听全包与第二乐段实际通过 FFplay 解码并按时钟播放到虚拟声卡；另抽取第二段开头 3.2 秒至音频接口，本代理环境不接收听觉输入。听感、扬声器表现与真人音高判断留白。FFprobe 识别成曲为 48 kHz、双声道、PCM16、1,748,571 帧。独立用 Python wave 解码，第三段第 14.1–15.9 拍双声道最大绝对码值均为 0，第 16.1–16.5 拍恢复至 17,694 与 17,056。例谱和音乐共用马达、气门与离散孔位；演奏物理量代表数值模型。

单独按 JSON 的 groups、offsets、move 造出孔位集合，逐一尝试 1–720 格的圆周平移。对盲听 WAV 的每段中心一秒独立取 FFT 和 600 / 4,800 帧移位后的相对 L2 差，得到下表。位置集合的最小平移解释几何周期，频谱实测说明最强峰可以另落一处。

| 匿名片段 | 揭晓轨 | 孔数 / 重复格 | 几何 Hz | PCM 主峰 Hz | 12.5 ms / 100 ms 移位差 | RMS dBFS |
|---|---|---:|---:|---:|---|---:|
| A | fold | 24 / 90 | 80 | 560 | 0 / 0 | −18.001 |
| B | home | 24 / 30 | 240 | 240 | 0 / 0 | −18.001 |
| C | fifth | 36 / 20 | 360 | 360 | 1.519 / 0 | −18.000 |
| D | slip | 24 / 720 | 10 | 560 | 0.2513 / 0 | −18.001 |

核过三份实物参照的公开入口。Harvard 的 24、30、36、48 孔盘把孔数与三度、五度、八度对应起来。Iowa 教学页要求操作者把气流移到不同孔列。Smithsonian 描述声笛的转盘与间歇气流背景。本作品的可检验发展是将孔列分簇、挪单孔、移位波形，分别展示周期与谱峰。[Harvard](https://sciencedemonstrations.fas.harvard.edu/presentations/siren-discs) · [Smithsonian](https://amhistory.si.edu/science/sirens.htm) · [Iowa](https://instructional-resources.physics.uiowa.edu/3c2030-siren-disk-seebeck-siren)

## 两项修订及复验门槛

1. **自选种子的版次。** 复制 examples/triptych.json 为 author-edit.json，末轨 move 改为 `[[7,2,3]]`，首段第一条 home 气门时值从 0.65 改为 0.85。以下三次渲染均成功。与初始示例相比，编辑版两张 SVG、成曲与原谱的字节均改变，成曲 SHA-256 前缀为 `4a76683442bbee6f`。但 reviewed 与 reopened 的 8 个文件中只有 6 个一致。blind.wav 和 key.tsv 改变，A 从 slip 换成 fold。explicit 的 8 个文件全部相同。实现只拷贝源谱并以命令默认值洗牌，种子留在上一次 shell 命令里。听者交回“A”的判断会错配音轨。作者需给成品保存可恢复的随机顺序或种子，提供明确重开入口，已有谱仍能读；复验两个不同自选种子、无额外记忆重开、明确要求新顺序，以及音频与答案的一致性。

```sh
python -B aperture.py render author-edit.json reviewed --seed 7
python -B aperture.py render reviewed/score.json reopened
python -B aperture.py render reviewed/score.json explicit --seed 7
```

2. **错误音频的退出状态。** `SDL_AUDIODRIVER=dummy python -B aperture.py listen does-not-exist` 打印 No such file or directory 后退出 0；另建 broken/triptych.wav 写入普通文本，执行同一 listen 命令也在提示 Invalid data 后退出 0。FFplay 在本环境对这些失败发生后仍以 0 结束；外层只检查进程返回值。作者需让缺文件、伪 WAV、截断 WAV 走非零和明确可恢复诊断，合法盲听/选段播放仍成功。

图版的原始观察见 [截图盲评](blind-v1.md)。在两张成品图中可以读出音轨、孔宽、各段入点和速度，但未标示改动的环、组及孔位。给出可开关的局部对位图或两版精确几何差异，并能与同一演奏条件的短试听对应，可缩短从某个改孔到声响变化的验证过程；保留无人为标记的盘图便于首听。
