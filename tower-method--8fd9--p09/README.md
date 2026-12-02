# 钟楼谱局

在排练前，指挥可以把换钟方法和每个 lead 的口令写成 JSON，运行一次就得到逐行钟序、首个重行的位置和可播放的 MIDI。以六钟 Plain Bob Minor 的课堂练习为例，依次执行 single、bob、single，三段结束时应分别得到 **132564、132645、123456**。

## 先听一段

可直接下载或打开 [课堂 MIDI](examples/classroom/touch.mid)，再对照 [37 行排练谱](examples/classroom/rows.tsv) 和 [查重报告](examples/classroom/proof.json)。第 0 行是起始 rounds，即按钟号从小到大依次敲击。第 1 至 36 行各执行一次换位。每行从左到右依次敲，每个数字都是钟号。

在项目目录用 Python 3.9 或更新版本运行。标准库已包含全部运行依赖。

```sh
python3 tower.py prove examples/plain.json
python3 tower.py render examples/classroom.json rehearsal
```

第一条命令验证五个 plain leads，共 60 次变换。第二条命令创建 rehearsal 目录，包含 rows.tsv、proof.json、touch.mid。输出目录的父目录需要存在，目标目录名称请选用尚未使用的名称。MIDI 可在支持标准 MIDI 的播放器或编曲软件中打开，实际音色取决于合成器。

## 跟自己的钟排练

可先打开 [6 号钟练习音频（MP3，68 秒）](examples/classroom/practice.mp3)。成品用 FluidSynth 2.4.4、TimGM6mb 1.3 将个人谱的 MIDI 合成为双声道 44.1 kHz，编码前统一提升 12 dB；回读 MP3 峰值为 −9.9 dBFS。

听 [6 号钟练习 MIDI](examples/classroom/practice.mid)，同时打开 [6 号走位谱](examples/classroom/practice.tsv)。6 号用较响的钟琴声，其余五口钟保持较轻的管钟声。每遇到木鱼音，就按谱上的 `say` 喊出口令。第一个 single 提示在第 10 行第二击，此时先响的是 3 号钟，第二击是 1 号钟。你敲 6 号时排在第五位，紧随 2 号钟。第 12 行的 single 才改变段尾换位。

导出另一口钟时替换最后一个参数。下面的命令生成普通排练三件套，外加 `practice.tsv` 和 `practice.mid`。

```sh
python3 tower.py render examples/classroom.json treble-rehearsal --follow 1
```

个人谱的 `place` 是本行自己的钟位，`movement` 写明比上行向前、向后或留位，`strike_after` 给出应紧跟的钟号。自己先敲时，这一栏显示“领头”。`say_place` 指全队喊令时刻在**该行第几击**，与自己的钟位分开记录。

## 改编触段

从 [课堂输入](examples/classroom.json) 复制一份。将 touch 改为下面四项，先练习两个 plain 后接一个 bob，再重复这组三个 leads。

```json
[
  {"method":"PB","repeat":2}, {"method":"PB","call":"bob"},
  {"method":"PB","repeat":2}, {"method":"PB","call":"bob"}
]
```

这段 PPBPPB 总长 72 次变换。要拼接不同的方法，在 methods 中为同一钟数添加第二个方法，再在 touch 中使用其名称。每个 lead 都承接上一段结束时的钟序。

| 输入项 | 约定 |
| --- | --- |
| title、stage | 标题，钟数 3–12。钟号依次为 1 至 9、0、E、T。 |
| methods | 名称对应一个方法。pn 定义一个完整 lead，calls 为可选的口令名到单个末次变换的映射。announce 可为该方法指定喊令时机。 |
| touch | 有序数组。每项包含 method，可选 call 和 repeat。默认值分别为 plain 与 1。 |
| bpm | 每分钟四分音符数，范围 30–240，默认 90。每个四分音符含四个钟击间隔。 |
| 名称与容量 | 名称最多 80 字符，首字符为文字、数字或下划线，其余还可用空格、句点、短横线。输入限 256 KiB、每方法记号 8192 字符、每作品 50000 次变换。 |

### 钟位记号

- `x`、`X` 或 `-` 令相邻位置成对交换，适用于偶数钟。数字串表示该次保持不动的**位置**。例如六钟的 `14` 固定第 1、4 位，交换 2↔3、5↔6。
- 可紧接交叉记号书写，也可用句点或空白隔开每次变换。留位按位次递增。若外侧剩下奇数个位置，自动补上第 1 位或最后一位。内部孤位会报错。
- `x16x16x16,12` 将逗号前的半段正向执行，随后从倒数第二个变换倒放至开头，最后执行逗号后的单个变换。也接受相同含义的 `&x16x16x16,12`。完整写法为 `x16x16x16x16x16x12`。
- 口令只替换该 lead 的最后一次变换。六钟 Plain Bob 的 bob 用 `14`，single 用 `1234`。谱上 call 列是变换**生效**的位置。方法上设置 `"announce":{"rows_before":2,"place":2}`，会在每个有口令的 lead 末行之前两行、该行的第二击生成喊令提示。例谱的 say 列分别在第 10、22、34 行出现。rows_before 可取 1 到 lead 长度减一，place 在 1 到钟数之间。时机由编排者根据方法指定；plain 和没有配置 announce 的方法仅输出正常钟音。
- 普通 MIDI 将喊令写成 UTF-8 cue point 元事件（FF 07），支持的编辑器可查看其文字。个人练习 MIDI 还会在同一时刻敲一次 GM 高木鱼。所有口令共用此提示声，具体名称见个人谱。播放依赖播放器的 GM 音色支持。
- 采用同钟数、相邻交换的静态方法子集。跳位、随行决定的动态方法、靠 calling position 自动找 lead、跨多个变换的口令、自动搜索配方和按整 extent 分组的真值规则均超出此方言。

### 如何读证明

- `true-closed` 表示最后一行回到 rounds；起始行与此前各行全部互异。唯一允许重现的是用来闭环的末行。
- `unique-open` 表示各行互异且尚未回到 rounds，适合排练片段。`false` 表示重复，报告保留 first_repeat 的钟序、首次与再次出现的变换编号。两种状态均返回退出码 1。完整真闭环返回 0，配置或输出错误返回 2。
- 对于 10 个连续的 Plain Bob Minor plain leads，第 120 行与开头闭合，但第 60 行已经撞到第 0 行。结果是 false。检查涵盖 lead 内部，单看段末钟序会漏报。
- MIDI 使用单轨 SMF 0、480 PPQ 和 GM Tubular Bells。末钟为 C3，其余沿大调音阶向上。B 为 backstroke，H 为 handstroke；每个 H 行前留一个额外钟击间隔。第 0 行 B 帮助听者建立起始钟序，末行 rounds 也播放。

## 用户工作流与参照

1. CCCBR 六钟方法目录的 11349 条目记录了 Plain Bob 的完整变换、回文对称和 lead 长度。我们以该条目校准半段展开，再用 Composition Library 的 135264 和 60 变换作为独立于实现的预期值。实际查阅了目录行和方法详情，项目只带小型算例。[CCCBR Methods Library](https://methods.cccbr.org.uk/text/CCCBR_Plain6.html) · [Composition Library](https://complib.org/method/11349)
2. Association of Ringing Teachers 的教师手册安排学生在 plain course 后练习短触段，列有 SBS 36 和 PPBPPB 72。其 handbells 教材要求学习者写出段末钟序、辨认调用位置。由此选择可编辑配方、每段检查点和短排练音轨；这属于已记录的教学需求，尚未进行本地钟队的用户访谈。[教师手册第 3–4 页](https://ringingteachers.org/application/files/3816/2558/3383/Plain_Bob_Minor_Workshop_-_Teacher_Notes.pdf) · [Calling touches](https://ringingteachers.org/handbells/calling-touches)
3. Blueline 的方法页同时提供简写、展开写法、数字谱和 grid 下载，便于乐手检查个别钟的走位。本项目着重将同一份呼叫编排输出为机器可读的逐行谱和顺序一致的 MIDI。比对依据来自其公开方法页。[Blueline](https://rsw.me.uk/blueline/methods/view/Plain_Bob_Minor)
4. 编译时的隐含外侧留位遵循 CCCBR Framework 第二版附录 A。Roan 手册展示了更广泛的方法分类、方法库检索和跳位支持。本工具接受显式方法输入，用小方言保证能逐行解释回环证据。[Framework 附录 A](https://framework.cccbr.org.uk/edition2/placenotation.html) · [Roan 手册第 5 章](https://ringing.org/roan-manual.pdf)

## 运行验证

```sh
python3 -m unittest discover -s tests -v
python3 tests/check_midi.py
```

第二条需要 JDK 17+，用 Java Sound 解码实际 SMF。普通谱校验 222 对音符与三次喊令 tick。个人谱另外用手写的相邻交换对重建 SBS 的所有行，核对 6 号的 37 行走位、音色和提示声；再取消预设改跟 1 号，确认整段没有喊令提示。Python 测试也从 CLI 重导五个文件与样例逐字节对照。参见 [阶段记录](evidence/stages.md)。

项目负责人为 P09。notation.py 编译换位，tower.py 负责触段、证明与导出。源码、原创文档与生成的样例采用 [MIT 许可证](LICENSE)。引用网站的资料仍按原站条款使用。

[独立评审、反例与复验记录](../_lab/batches/20261202-8fd9f3ac07/reviews/P09/)

练习音轨使用 Tim Brechbill、David Bolton 的 TimGM6mb 音色库。Debian 将该 SF2 文件标注为 GPL-2；本目录随谱提供合成的 MP3。音色库可从 Debian 软件包取得。[Debian 音色库来源](https://packages.debian.org/source/stable/timgm6mb-soundfont)
