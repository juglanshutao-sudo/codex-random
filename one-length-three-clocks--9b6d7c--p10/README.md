# 一把尺，三种步速

一首两分钟的原创打击乐三重奏。剪刀先开口，折尺隔桌应答，踏板最后落地。数着折尺的一声一声走过第 42 秒，会发现别人的脚跟已经踩在你数的拍子上。

**[播放完整作品 · 2′00″，立体声 WAV](audio/01-one-length.wav)**　·　[打开四页总谱](scores/00-full.pdf)

### 两次交接

| 位置 | 音乐里的动作 | 试听 |
|---|---|---|
| 0:36–0:48 | 手按原先的慢拍敲两下，同时听尺弹三下。0:42 起，脚踏进尺的每一下，尺音保持 500 毫秒的间距。 | [原混音](audio/02-lend.wav) · [分别跟旧拍、新拍](audio/02-lend-count.wav) |
| 1:24–1:36 | 剪刀保持快拍，在三快拍中听到两步踏板。1:30 起，剪刀退开，踏板的 750 毫秒间距成为回家的步速。 | [原混音](audio/03-return.wav) · [分别跟旧拍、新拍](audio/03-return-count.wav) |

每段拍点对照长 25 秒。前 12 秒用旧拍，静 1 秒，再用新拍重放同一段。右侧较高的短音是辅助拍点。两遍的交接分别在片段的 0:06 与 0:19。

### 合奏

每人带走自己的分谱。任选替代物，先做到剪刃的高频擦合、尺子的短木响、脚跟的低沉落击彼此可辨。全曲 48 小节，均为四拍。每拍在纸上划成六格，四条主刻度对应一、二、三、四拍。首拍由剪刀手示意，全曲在第 48 小节第四拍合桌，待余响散去。

- [剪刀 · 三页分谱](scores/01-scissors.pdf)。第 9 小节休止；第 10 小节第三拍后半拍（0:28.875）再入。第 10–13 小节依次剪 3、5、5、2 下，第 14–15 小节休止，到第 16 小节第一拍后半拍再入。
- [折尺 · 三页分谱](scores/02-rule.pdf)。第 13 至 16 小节先于另外两人形成并保持每半秒的尺度。第 27 小节停手，第 28 小节最后半拍抢入。
- [踏板 · 三页分谱](scores/03-treadle.pdf)。第 21 小节离开，第 22 小节最后半拍抢入。第 36 小节开始用一连串等距的脚步跨过小节线，最后用手掌合桌。

### 自己接一回

| 拿哪一份谱 | 播放什么 | 何时接入 |
|---|---|---|
| 折尺 | [先听合奏，再接木尺 · 30 秒](rehearsal/01-play-the-rule.wav) | 每遍先报四个慢拍。首遍听尺，次遍从 0:18 接下尺声；0:24 踏板跟上你的拍子。 |
| 踏板 | [先听合奏，再接踏板 · 28 秒](rehearsal/02-play-the-treadle.wav) | 每遍先报四个快拍。次遍从 0:16 开始打出两步对三拍，0:22 转回开头的速度。 |
| 剪刀 | [只听剪刀的停手与再入 · 21 秒](rehearsal/03-find-the-scissors.wav) | 先报四拍，再从 m9 开始。空完四拍，等到 m10 第三拍后半拍，于试听的 0:07.875 轻轻合刃。 |

要只听自己的声部、留下两位伙伴，或连续练同一段，可以从项目根导出 WAV：

```sh
python src/practice.py --part scissors --passage reentry --mode minus --repeat 3 --output my-duo.wav
python src/practice.py --part rule --passage lend --mode solo --repeat 4 --no-count --output my-loop.wav
```

`--part` 可选 `scissors`、`rule`、`treadle`。`--passage` 可选 `reentry`（0:24–0:42）、`lend`（0:36–0:48）、`return`（1:24–1:36）、`whole`（整首）。`solo` 独奏，`minus` 只留两位伙伴，`all` 保留合奏，`exchange` 逐遍交替合奏与缺席。每遍先报四拍；`--no-count` 把原长片段首尾直接连接。`--repeat` 支持 1 至 8，交替至少两遍。

### 从谱面重做

[原始 48 小节谱](input/chart.txt) 每行依次为剪刀、折尺、踏板。每个整数表示小节中的格号 0 至 23。`+` 是重击，`.` 是轻触，`!` 是踏板演奏者合桌，`-` 表示整小节休止。区段的速度与文字排练提示在 [score.py](src/score.py)。合成器仅用代码生成声音，固定随机种子使同一环境的输出可复算。

已有的 WAV 和 PDF 可离线直接打开。重制用 Python 3、NumPy、SciPy、ReportLab，验证 PDF 用 Poppler 的 `pdfinfo` 与 `pdftotext`。在项目根执行：

```sh
python -m pip install -r requirements.txt
python evidence/v0/probe.py
python src/render.py
python src/print_scores.py
python src/verify.py
python src/timbres.py
python src/verify_entries.py
python src/verify_practice.py
```

有音频输出的机器可用以下命令连续播放到结尾：

```sh
ffplay -nodisp -autoexit audio/01-one-length.wav
```

[制作记录和核验边界](evidence/production.md) · [参照作品与比较](evidence/references.md) · [编码起音的原始测量](evidence/decoded-pivots.csv) · [机器可读的检查结果](evidence/verification.json)

[V2 再入校订与前后谱例](evidence/v2/changes.md) · [V3 分声部排练的制作与测试](evidence/v3/changes.md)
