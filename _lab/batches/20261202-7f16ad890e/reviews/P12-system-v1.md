# P12 汇合点卡农 · V1 独立审查

独立评审 systems · 2026-12-03 · 冻结提交 `0c73db2911f57f36f264055c859d36cbd3bd7aee`。以下实验使用冻结文件的临时副本，Python 3.12.14。

## 需要修正的导出问题

`canon.py` 的 `artifacts` 以默认六位有效数字的 `:g` 写入 `events.tsv` 的 beat 和 release_beat。合法的两条长时值音因此可以在谱表中落在同一拍、且时值显示为零。中等影响。MIDI 起落正确，编辑者依靠时间谱定位原主题时会得到错误数据。

复现时以 `examples/crossing.json` 保留原三个声部，令各声部 profiles 均为 `[[1,1],[1,1]]`，theme_end 为 1000.003，end_second 为 6。三个音的“拍、时值、音高”依次为 `(0,1,60)`、`(1000.001,0.0006,65)`、`(1000.002,0.0008,68)`，力度均 90。唯一锚定在 1000.001 拍、4 秒。运行 `python -B canon.py render probe.json new-take` 和 `python -B canon.py verify new-take` 均退出 0。Glass 后两行的起拍/结束拍均是 `1000 / 1000`，实测起落却分别为 tick 7680–8832、9600–11136。建议两列使用可往返为原数值的文本格式，并将近邻拍号回读与源主题逐行核对。

## 演奏与试听文件

- 运行 `python -B evidence/v0_probe.py`、`python -B evidence/v1_workflow.py` 与 `java evidence/ReadMidi.java demo/performance.mid`。原音频和 MIDI 可重渲染，改 A 为 4.375 秒后 B 仍是 8.2828125 秒，文件散列随之变化。非法静音区锚、负速、重复时间、越界音高及 PCM 字节修改均如预期报错。
- OpenJDK 21.0.13 的 Java Sound 从 MIDI 文件读到 4 轨、960 PPQN、60 次起音和 12.25 秒末端。A 的 81/69/57 三音同在 tick 7440，B 的 77/65/53 同在 15903。
- 另用 `wave.readframes`、NumPy 2.3.5 读取完整有符号 PCM。双声道各 399,040 帧，32 kHz，峰值为满量程的 0.86996。开始后 10–250 毫秒左/右 RMS 为 0.16446/0.05030。3.91–4.12 秒混合声道汉宁窗峰值含 219.0、438.1、881.0 Hz；8.33–8.56 秒含 173.9、347.8、700.0 Hz，分别符合三个八度上的 A、F。此次使用音频解码、频谱与独立 MIDI 解析，未做主观听感评分或 DAW 实机导入。

Willey §5.2 描述将 Study 37 转成 MIDI 并用多个合成通道演奏，§7.6 谈到独立声部的音色与声像。PolytempoComposer 手册将控制点定义为指定拍对应的绝对时间。作者把两者落实成可修改的锚和分轨文件。另核对了 SCAMP 时钟示例与《Canons for Conlon》的多速度创作背景。[Willey](https://www.mtosmt.org/issues/mto.14.20.1/mto.14.20.1.willey.php) · [PolytempoComposer](https://polytempo.zhdk.ch/documentation/polytempoComposer.html) · [SCAMP](https://scamp.marcevanstein.com/examples/time_clocks.html) · [NIME](https://nime.org/proc/nime2021_68/)
