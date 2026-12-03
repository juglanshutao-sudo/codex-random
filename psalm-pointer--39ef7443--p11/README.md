# 诗篇调指谱 · Psalm Pointer

给一节原创短诗手分音节、标出词重音，把两个半节套入可编辑的吟唱公式。领唱者可先看哪里有不同落点，再把选定配词带去排练。

[看双半节指谱](demo/dawn/score.svg) · [听跟唱音轨](demo/dawn/practice.wav) · [取 GABC 谱](demo/dawn/score.gabc) · [查逐音节依据](demo/dawn/underlay.json)

只需 Python 3.9+ 标准库，本地离线运行。以下路径均相对项目目录，导出目录须为新目录。

```sh
python3 pointer.py list examples/dawn.json
python3 pointer.py compare examples/dawn.json --against tones/arches.json
python3 pointer.py point examples/dawn.json --out my-dawn
python3 pointer.py verify my-dawn
```

第一半节在 **riv** 上中止，第二半节的单重音终止式在 **wa** 收束。将 River 换成 Arches 时，可见第二半节的 **hand** 加入终止式，**its** 转作准备音。对着谱唱时，在每个歌词音节上唱完其上方所有音符，然后换音节；半节间换气。WAV 以第四线 C5 给出练习定调，按音簇发音，无人声歌词。可在适合音区移调演唱。

## 改词、选落点

输入文件有标题、`mediant`（前半节）、`termination`（后半节）和 `locks`。空格分词，词内短横线分音节。星号把一个音节标作首选词重音，问号标作可用的次选重音，例如 `*riv-er` 或 `?pale`。每个公式重音必须落在其中一种标记上。其余位置可以有词重音，诵读中仍保留自然语言读法。单半节可有 1–64 个音节；每音节最多 24 个字符，支持 Unicode 字母、组合附标及常见标点。

```sh
python3 pointer.py list examples/fork.json
python3 pointer.py point examples/fork.json --pick 1,2 --out my-fork
python3 pointer.py list examples/revised.json
python3 pointer.py list examples/short.json
```

第二个例子的 `hold / still / light` 各有同权落点。`--pick 1,2` 取中止第一个和终止第二个，令 **still** 承担重音。把 `examples/fork.json` 与 `examples/revised.json` 对照，后者在终止半节第 4 音节锁定 `preparation`，并保存领唱理由；于是 **still** 转为准备音、**light** 转为重音。这样修改不涉及前半节。短句示例只有一个终止音节，CLI 报出仍欠一个准备音节，返回状态 2。若音节够但重音不合，提示哪一格需要重音，或哪一个角色锁有冲突。位序按每半节从 1 起算。

## 从现有排练谱修订一次终止式

[原谱：still 上重音](demo/held-still/score.svg) · [修订谱：light 上双音](demo/held-light/score.svg) · [聆听回唱练习](demo/echo/drill.wav) · [查看逐音时刻](demo/echo/cues.tsv)

```sh
python3 pointer.py revise demo/held-still --half termination --accents 5 \
  --reason "Let the last word carry the cadence." --out my-light
python3 pointer.py verify my-light --parent demo/held-still
python3 pointer.py point my-light/verse.json --tone my-light/tone.json --out my-reprint
```

第 5 个音节是 **light**。修订后 **hold** 改诵音，**still** 唱准备音，**light** 一字连唱 hf 两音收束。修订命令先校验来源版本，再把目标重音位置和理由写入新版本，两份源文件可直接重新配谱。账本记录父版本 SHA-256、旧新重音与每处实际改变。传入 `--parent` 会从父谱重放最后一次修订，复核历史链、音符与理由。新谱可以接着修订。

`--accents` 中每个编号都应为已标 `*` 或 `?` 的音节。双重音调式需按阅读顺序给出两个编号，例如 `--accents 6 9`。此操作替换指定半节先前的重音锁，保留其余角色锁并尊重另一半节已经选定的候选。想改词时复制 `verse.json` 编辑后运行 `point`；文字增删后按新的 1 起算位置检查锁。

## 单练、跟唱与留白回唱

```sh
python3 pointer.py drill demo/held-light --half termination --repeat 2 \
  --transpose -5 --speed 80 --echo --out my-echo
```

`my-echo/drill.wav` 只播放选定半节。本例降五个半音，以原速 80% 循环两次。开启 `--echo` 后，每次提示音唱完先停半秒，再留出与提示乐句等长的静音供独唱。两轮之间另留 0.75 秒。可选 1–6 次、上下一个八度、50–150% 速度。每音的歌词、词序、角色、谱字、实响 MIDI 音高以及静音窗的起止采样帧和秒数，均可从 `cues.tsv` 核对。练习音区只作用于所导出的练习轨。

## 调式与选择规则

可复制 [River](tones/river.json) 或 [Arches](tones/arches.json) 的 JSON 改谱。`intonation` 仅用于前半节，固定占用开头音节；之后可以有零至多个 `tenor`。每半节的 `preparation` 固定在第一个公式重音之前。`accents` 包含一至两个重音组。一个组中的第 k 项处理 k−1 个非公式重音的尾音节，例如 `["hf","h f","h g f"]` 可在单一重音上连唱 hf，或分两、三个音节收束。谱字 a–m，固定 c4 谱号，谱字 j 对应最上方的 do。每音簇最多四音。修改后用 `--tone PATH` 传入。

程序从右往左枚举有界尾型，对共同的左边界子问题缓存。锁定角色和重音资格是硬约束。可用方案按重音强度和比较（星号 2、问号 1）。CLI 枚举全部最高分方案，并按重音位置序排序；有并列时，导出需要明确选项。比较两个有并列的调式时，分别传 `--pick` 和 `--against-pick`。

## 导出与校验

- `score.gabc` 是单声部 GABC。相邻同词音节之间无空格，一音节多音共享括号。
- `score.svg` 是可缩放四色排练谱，音节下有角色文字；它简示音簇走向，传统纽姆连笔请使用 GABC 排版。谱面标题沿用输入，控制标签采用英语。
- `underlay.json` 保存原文、锁定理由、公式、选择和每个音节的角色与音簇。新版还直接输出 `verse.json` 和 `tone.json` 两份可编辑源文件。
- `practice.wav` 为单声道 16 kHz 等节拍为主的排练旋律，重音略延长。乐句的自由节奏留给领唱。
- `verify` 检查整套排练文件：对照 `manifest.json` 中各文件的 SHA-256（V3 含两份独立源文件），再重新配词，回读 GABC、重绘 SVG、重建 WAV 并逐字节比较。早期格式 1 没有清单时仍会重建所有排练文件。清单可发现意外损坏或混入另一版本，作者身份需通过其他渠道确认。
- 导出成功后只列实际取用的两个半节落点，显示候选序号、音节编号、词和权重。

```sh
python3 -m unittest discover -s tests -v
python3 tests/oracle.py > /tmp/psalm-oracle.csv
python3 tests/check_gregorio.py demo/dawn
```

最后一条另需 Gregorio 6。其余命令与样例均可离线独立运行。支持人工分音节的两半节和两个有界模板，复杂装饰音、变谱号、多节自动起音与历史调式例外未建模。

## 演进与证据

[V0 手算假设](evidence/v0/HYPOTHESIS.md) · [V0 原始探查](evidence/v0/result.json) · [V1 功能与实测](evidence/v1/REPORT.md) · [三项调研参照与需求依据](RESEARCH.md)

[V1 独立外审](docs/reviews/arts-v1.md) · [V2 外审修复与可运行源码快照](evidence/v2/REPORT.md) · [V3 修订、回唱练习与复核记录](evidence/v3/REPORT.md)
