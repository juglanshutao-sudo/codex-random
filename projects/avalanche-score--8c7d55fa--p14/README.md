# 沙落成章

一部 66.38 秒的立体声室内乐。第一幕敲一块尚能承重的地面，第二幕把同一块地推到决口，第三幕沿边缘绕出去。全曲共用一盘沙；上一幕留下的地形就是下一幕的起点。

**[播放或下载全曲 FLAC](edition/album.flac)** · [三幕聆听谱](edition/atlas.svg) · [分轨索引 CUE](edition/album.cue) · [投粒原谱](score.json)

![三幕聆听谱，三行分别显示音高随时间的变化和沙盘各格累计倾倒次数](edition/atlas.png)

| 全曲时间 | 乐章 | 听什么 |
|---|---|---|
| 0:00.00 | I 叩土 | 木击先落在左侧，低音标出每次投粒的起点。第二拍附近的小应答逐渐长成一串。 |
| 0:21.18 | II 决口 | 左右交替投粒，簧音聚成颤动的音团。中段从三记一组转为每拍施压；穿过边界的波次带出短促的高音。 |
| 0:40.38 | III 潮线 | 投粒移向四边。玻璃音的尾部彼此相接，根音阶梯式下行。最后一投落在左下角，散失声响过之后留白。 |

## 从投粒到录音

投粒谱给定每幕的速度、节拍、根音、音阶和投粒坐标。固定种子产生 7×7 初始床面，格高为 2 或 3。一格有至少四粒就向四邻各交一粒，走出边界的粒进入汇。每一轮先标定所有失稳格，每格只倒一次，到下一轮才重查；每次投粒后等到全盘稳定才作下一投。本作所称「波」专指这一个同步时间步。

每波触发一个主音。参与倾倒的格子越多，主音越响；它们的横向重心决定声像，纵向重心和四步音程轮廓共同选取幕内音阶。起始波另奏低音，散失波另奏金属边音。三幕由人写下投粒、音色、根音与速度的弧线。一次投粒内部的音串听从模拟，波数多时压缩入下一投前的时窗。振荡器、包络和两次短反射直接合成全部声音。

逐波[账单](edition/ledger.json)内，`at` 是从零开始的立体声帧编号，`sites` 用 `y × size + x` 编号，(0,0) 在左上。每个投粒、波次均记录变化前后的质量。以 **II.05.02** 为例，第五次投粒在 (5,4) 加入 11 粒。第二波的三个格在同一列，盘内仍有 107 粒。录音第 534025 帧（24.218821 秒）奏出偏右的 E♭4（MIDI 63），没有边音。[完整事件](evidence/trace-II.05.02.json)

## 在本机演奏

进入本项目目录。渲染需要 Python 3.11+ 与 NumPy。核验发行录音与播放需要 FFmpeg（含 ffprobe、ffplay），用其他支持 FLAC 的播放器也可听全曲。本次核验使用 Python 3.12.14、NumPy 2.3.5、FFmpeg 7.1.5。

```sh
python -m pip install -r requirements.txt
ffplay -nodisp -autoexit edition/album.flac
python perform.py render --out build
python perform.py replay edition/ledger.json build/from-ledger.wav
cmp build/album.wav build/from-ledger.wav
python perform.py trace II.05.02 --solo build/reed-note.wav
```

`render` 会写出整曲 WAV、可缩放图谱、账单和指向 WAV 的 CUE。两种 WAV 生成途径应当逐字节一致。`--solo` 导出所选波的两秒试听，独立归一化，适合辨认音色。FLAC 为 22,050 Hz、16 位双声道，1,463,601 帧。保留它即可无损还原整曲。

```sh
python perform.py render --seed 170320 --out build/another
python perform.py render --mirror --out build/reflected
python perform.py trace I.01.01 --ledger build/another/ledger.json
python perform.py trace II.00.00
```

换种子只更换初始床面。后一个种子令 53 次投粒中的 50 次改变波数。镜像将床面和投粒同时左右翻转，原谱的 654 个波保持时间、流失量和音高，整个成品交换左右声道后逐样本相同。最后一行演示不存在的 ID，预期退出码为 2。可复制修改 `score.json` 的各幕 `drops`，再传 `--score` 演奏；每行按「幕内拍、列、行、粒数」排列，允许某幕完全休止。[对照数据](evidence/counterfactual.json)

## 验收与边界

```sh
python -m unittest -v tests
python verify.py
python compare.py
```

测试包含 256 个 2×2 稳定床面与四个投粒位置的穷举。逐次选最后一个失稳格的串行求解器独立给出终态与倾倒次数。另一种基于邻域收集的实现重新核查发行版的每波格子、失稳与耗散。初始 113 粒，加 614 粒，散失 630 粒，最后余 97 粒。第二幕平均每秒 23.07 波，第一、三幕各为 5.67、3.79 波。

`verify.py` 还核验谱面和索引，解码 FLAC，逐字节对照从发行账单合成的 PCM。发行环境下的 SHA-256 和各幕数字电平见[核验数据](evidence/verification.json)，其中电平参考为数字满量程。跨处理器或 NumPy 构建的浮点振荡器可能产生末位差异。

本次实际通过 FFplay 的 SDL 磁盘音频后端播完整曲；捕获的首个到最后一个非静音帧之间的 PCM 与独立解码相同。环境没有实体音频输出，未做扬声器或耳机的人工听评。详见[播放复核](evidence/process.md)。本作模拟的是离散开边界模型，观众不能凭录音反演每一格的沙量；查账单即可还原物理过程。

[创作参照与许可](references.md) · [V0–V3 制作记录](evidence/process.md) · [事前登记](evidence/registration.json)

[独立评审、问题处理与复验](reviews/README.md)
