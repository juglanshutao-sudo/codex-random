# 回不到原调的合唱

一段给室内合唱指挥与和声学生的四声部排练。男低音从 C3（132 Hz）出发，五个纯律和弦之后，末尾的 C3 低了约 21.51 音分。要唱回起点，可以在第 5 拍让男高音重新起唱 A3，升高这一个音差。

**先听原谱** [五个和弦的合唱](examples/drift/mix.wav) · [单听男低音首末 C3](examples/drift/B.wav)。**再听修订** [回到起点的合唱](examples/repaired/mix.wav) · [单听男高音的改动](examples/repaired/T.wav)。两版均长 6.875 秒。对照男高音分轨的 2.50 秒处，原谱让 A3 连续穿过和弦边界，修订谱在这里重新起音。文件夹内另有女高音 S、女低音 A、男高音 T 和男低音 B 的全部分轨。

## 自己放开一条延音

在本目录打开终端。Python 3.10+ 可查谱和改谱。导出声音与音频测量需要 NumPy，本次使用 Python 3.12 与 NumPy 2.3.5。程序在本地运行。

```sh
python choir.py check examples/drift.choir
python choir.py check examples/locked.choir
python choir.py release examples/locked.choir 8 -o my-rehearsal.choir
python choir.py check my-rehearsal.choir
python choir.py render my-rehearsal.choir -o my-takes
```

第二条命令会在第 13 行发现矛盾，退出码为 2。报告先列最短证词，再逐项显示释放候选的整谱编译结果。此谱的第 6、8、10、12 行均可单独修复，承担音差的声部和拍位随选择改变。每次取一个新的输出路径。第三条命令给选中的延音加注释，保留原行号，经全谱编译成功后保存。第四条独立重开整首曲子，第五条导出立体声混音、四条单声道 WAV、每音的精确比值和频率表，以及可重新编译的谱本。成功退出 0，格式、缺锚和文件错误退出 1。[看完整见证](evidence/witness.txt) · [查看修订后逐音数据](examples/repaired/notes.tsv)

## 合唱团该让谁重新起唱？

在同一段和声上，给 I → vi 添加第二条延音，女低音 C4 与女高音 E4 一起保持。此时放开第 6 行的女高音 E4，女低音依然锁住这两个和弦，谱面仍在第 14 行冲突。另有三种单行修法均能把末尾 C 唱回 132 Hz。[双延音原谱](examples/parallel-hold.choir) · [整谱复编与替代回路](evidence/v2-parallel.txt)

| 选哪次重唱 | 原谱拍位及时间 | 改前一音 → 重唱音 | 独听与排练 |
| --- | --- | --- | --- |
| 第 8 行 · 男高音 A3 | 第 5 拍，2.50 秒 | 220 → 222.75 Hz | [试听男高音](examples/choices/L008-T.wav) · [对应整谱](examples/choices/L008-T.choir) |
| 第 10 行 · 女低音 D4 | 第 7 拍，3.75 秒 | 293⅓ → 297 Hz | [试听女低音](examples/choices/L010-A.wav) · [对应整谱](examples/choices/L010-A.choir) |
| 第 12 行 · 女高音 G4 | 第 9 拍，5.00 秒 | 391 ¹⁄₉ → 396 Hz | [试听女高音](examples/choices/L012-S.wav) · [对应整谱](examples/choices/L012-S.choir) |

三份 2.50 秒试听都把重新起音对齐在 1.25 秒处，涨幅均为 81/80（+21.50629 音分）。每份截取实际修订整谱的对应声部。可以先听三条独唱，再用选定的整谱导出四声部排练。下面三条命令分别展示证词、生成试听对照、渲染其中一个方案。

```sh
python choir.py check examples/parallel-hold.choir
python choir.py compare examples/parallel-hold.choir -o my-choices
python choir.py render my-choices/L010-A.choir -o my-alto-take
```

`choices.tsv` 提供原始延音行、两个事件及它们的和弦源行、重唱拍位与秒数、精确前后 Hz、比例、音分、试听中的起音秒数和修订谱文件名。包中保留原始整谱和所有候选的复编报告。试听各取相邻两和弦至多 1.25 秒，因此短和弦的切换点以该表为准。[三方式对照表](examples/choices/choices.tsv) · [包内原谱](examples/choices/source.choir)

一条延音能修复整谱，必定属于已知矛盾回路，否则该回路原封不动仍会失败。程序据此只试证词上的延音，但每次均从第一行重编到末尾，重新检查后续冲突和锚点。在第 15 行另添一条自相矛盾的主音约束，所有候选都会失败，程序报告单行释放无解及各自失败行。多行改写可由指挥另行编辑。[无单行解的原谱](examples/no-single-release.choir) · [逐项失败记录](evidence/v2-no-single.txt)

## 写谱

```text
tempo 96
chord I 2 B=C3@1 T=G3@3/2 A=C4@2 S=E4@5/2
anchor I.B 132
chord vi 2 B=A2@1 T=A3@2 A=C4@12/5 S=E4@3
hold I.S vi.S
```

- `tempo BPM` 可在首个和弦前指定一次，默认每分钟 96 拍。每个 `chord` 写唯一 ID、持续拍数、四个声部。按谱序无缝排布，从第 1 拍计数。
- 音名含明确八度，如 `F#4`、`Bb3`。同一和弦内任意两音的频率比等于两项 `@` 权重之比。八度也要写进权重，如 C3 与高八度 C4 写成 1 与 2。五线谱式音名用于指认事件，权重决定准确音高。接受正整数、分数或定点小数，各数字段至多 9 位。行首或空格后的 `#` 引入注释。
- `anchor 事件 Hz` 固定已声明音符的绝对频率，例如把 132 换成 130.81 可整体移调。每个发声连通分量需有锚，否则报告该分量最早和弦的行号。
- `hold 前 后` 将相邻和弦中同一声部、音名和八度完全相同的两个事件等频连接。合成器在此延续同一振荡和包络。未写延音的音会重新起唱。
- `close 前 后 [比值]` 要求后者频率除以前者等于指定正有理数，默认 1。可锁定首末主音，也能表达跨八度关系。它只改变音高约束。音频为 16 kHz、16 位 PCM。音高支持 24–3500 Hz，每和弦至少 20 ms，每次导出最多 180 秒。

### 手算首末音

每次用前一个低音乘以共同音在旧和弦的权重，再除以其在新和弦的权重。此谱的低音权重都是 1。

| 转接 | 保持的音 | 推算新低音（Hz） |
| --- | --- | --- |
| I → vi | 女高音 E4 | 132 × (5/2) ÷ 3 = 110 |
| vi → ii | 男高音 A3 | 110 × 2 ÷ (3/2) = 440/3 |
| ii → V | 女低音 D4 | (440/3) × 2 ÷ 3 = 880/9 |
| V → I | 女高音 G4 | (880/9) × 4 ÷ 3 = 3520/27 |

末音除以首音得到 80/81，换算为 1200 × log₂(80/81) ≈ −21.50629 音分。若锁住两个 C3 并释放 A3，后段三个和弦整体乘以 81/80，于是第 5 拍男高音从 220 Hz 变为 222.75 Hz。和弦内部六对声部的频率比全部保留。

### 为什么证词最短

每个“和弦 ID.声部”是独立顶点。每个和弦产生六对带比例的边，四声部按 B、T、A、S 顺序展开，锚点连到虚拟的 1 Hz 顶点。编译器按源码顺序纳入边。若一条新边与两端的已知比值不合，其前缀此前完全一致，所以所有矛盾回路都必须经过这一条新边。删掉它，问题便是找两端间边数最少的旧路径。BFS 分层，等长路径按整串源行号的字典序选择。逆向行走取倒数，最后逆走新边使证词闭合。报告给出每步行号、起止事件、拍位、方向、乘数与累计比。保证范围为首个矛盾所在的谱前缀。

有两项实现难点。音名相同的不同事件可以唱出不同频率，因此只在谱上有边时传播约束。合成则要区分连唱与同频再起唱，两条独立 WAV 可以直接听出差别。另一项是等长证词可能共享第一行，必须比较后续全串行号。[共享首行的反例](examples/tie.choir) · [不同长度的回路](examples/paths.choir) · [同端点的双边矛盾](examples/double-edge.choir)

## 三个参照

| 作品与可核查位置 | 参照能做什么 | 本作品的对应体验 |
| --- | --- | --- |
| William Sethares，《Tuning, Timbre, Spectrum, Scale》听例 S51–S53 | 同乐句依次提供纯律下漂、十二平均律与自适应调音版本 | 在同一四声部配置上重唱两遍，可独听承担音差的声部，手工选择松开哪条延音。[听例说明](https://sethares.engr.wisc.edu/html/soundexamples.html) |
| Zhou Fan，《Seminar Notes: The Mathematics of Music》，§2.2.3 | 以 C 为单位推导 I–vi–ii–V–I 通过共同音导致末尾 C 下移 | 用可编辑的四声部配置还原 80/81，把手推值与 WAV 测量逐音比对。原站访问返回 503，已查阅同一讲义的可读副本。[讲义原址](https://www.stat.yale.edu/~zf59/MathematicsOfMusic.pdf#page=22) · [已核对的同文](https://doksi.net/en/get.php?lid=25374) |
| Gustav Spoormaker，《Composing in Just Intonation》，§3.5，图 17，§3.5.1 | 巴赫 C 大调前奏曲前九小节的五限纯律实现下漂约 43 音分，作者逐项讨论调整声部、和声音程和插入和声等代价 | 选择其中的声部位移策略，把一枚音差分配给某次重新起唱，听合唱和独唱对应位置。[论文](https://www.diva-portal.org/smash/get/diva2%3A1869939/FULLTEXT01.pdf#page=20) |

历史邻项“音律排谱器”从给定音阶渲染，comma-grid 做温律投影。本作的输入精确到每次声部事件和跨和弦延音，输出包含可回查的最短矛盾回路。

## 实测与重现

```sh
python evidence/v0.py
python -B verify.py
python -B verify_audio.py examples/drift
python -B verify_audio.py examples/repaired --repaired
python -B verify_choices.py
```

V0 先验证同名 C3 能否下漂且能经一次释放精确复位，留下[算例源程序](evidence/v0.py)和[运行输出](evidence/v0.txt)。该原型只验证一条给定和声链。V1 加入文本编译、行号见证、改谱、分轨和 PCM 导出，试验正常操作、重开、输出冲突、错误比值、跨八度延音、缺锚、自环和双边冲突。对小谱的全部简单回路独立枚举，最短边数与编译器一致。新目录重渲染修订谱后，七个导出文件逐字节一致。[验收记录](evidence/acceptance.txt)

音频程序直接解码原版和修订版 WAV，以已知拍位定位窗口，对四条分轨共 40 个音独立找基频。验收阈值为与手算偏差小于 0.1 音分，最差实测 0.00059 音分。原版首末低音差 −21.50685 音分，修订版 0.00000 音分。两份立体声混音已解码，峰值分别为满幅的 0.69128 与 0.69452。[原版读轨](evidence/drift-pcm.txt) · [修订版读轨](evidence/repaired-pcm.txt)

乐谱声部配置、代码、合成音色、全部 WAV 和验证数据均为本项目自制，和弦进行与纯律理论参照上表。外部作品版权归各作者。本次证据来自合成排练样件；真人演唱时的音高稳定性、不同听者能否辨认一次音差，有待实际排练检验。


### 从 V1 评审到 V3

V1 独立评审针对源码提交 `1b71f16b` 提出双延音反例。V2 将证词中的延音逐条释放，保留整谱重编的首个失败位置，直接执行 `release` 同样须通过全谱校验。验收程序在样谱上另行删遍全部五条延音，包括证词外第 13 行，得到的可行集合恰为第 8、10、12 行。在尾部追加独立冲突后，集合为空。[V2 双延音证据](evidence/v2-parallel.txt) · [V2 无解证据](evidence/v2-no-single.txt)

V3 把 Sethares 的同乐句对照听法用于三个修复位置，并将 Spoormaker 所述声部调音取舍定位到可唱的拍位。三个修订整谱逐一重开，末音均为首音的 1/1。对每份 WAV 的变化前后分别进行独立频谱测量，得到 +21.50650、+21.50668、+21.50602 音分。比较包经完整重导出，所有文件逐字节相同。作者冻结后交由原评审复验。[V3 读轨与回归记录](evidence/v3-comparison.txt)
