# Mono Fold

定位双声道节目折叠到单声道时持续衰减的片段。先扫描，再用事件编号导出试听。报告的起止位置和导出操作共用同一组采样帧。适合在发布播客、广播素材和立体声音效前检查单声道兼容性。

## 运行

需要 Python 3.10+ 与 NumPy。输入为普通 RIFF/WAVE、双声道整数 PCM，支持 8、16、24、32 位。Python 3.12+ 还支持 PCM 子类型的 WAVE_FORMAT_EXTENSIBLE。示例可离线运行。

```sh
python3 -m pip install -r requirements.txt
python3 monofold.py scan examples/session.wav -o review.json
python3 monofold.py listen examples/session.wav --report review.json --event 1 --pad 0.25 -o check.wav
python3 monofold.py listen examples/robin.wav --start 0.2 --end 1.1 -o field-excerpt.wav
python3 -m unittest discover -s tests -v
```

示范会返回第 1 个事件，位置 **2.000 到 3.000 秒**，最差窗口完全相消。[四秒立体声场景](examples/session.wav) 的前三段分别是居中知更鸟叫、原始立体声鸟叫、右声道反相的居中鸟叫，第四段恢复居中。打开 [带前后对照的实际单声道试听](examples/audition.wav)，可听到两侧各 0.25 秒上下文，中间一秒静音。[事件报告](evidence/session.json) 给出原始帧号。示例来源及处理见 [素材记录](examples/SOURCE.md)。

## 报告的读法

程序将连续超阈值窗口合并为事件，用半开采样帧区间定位。每窗对左右声道分别移除直流均值，计算 M=(L+R)/2、S=(L−R)/2，报告的 loss_dB = 10 log10((平均M²+平均S²)/平均M²)。同相等电平为 0 dB，单边信号约为 3.01 dB，等电平反相为完全相消。高 loss 意味着这段素材值得试听。零 mid 的事件通过 complete_null=true 和 loss_db=null 表达。mid_dbfs 和 side_dbfs 是各自的均方电平，零能量记为 null。correlation 是去均值的有符号归一化相关系数。

默认以 100 ms 的非重叠窗扫描，立体声 RMS 至少 −60 dBFS、损失至少 6 dB 并持续 200 ms 才标记。尾部短窗按实际帧数计入持续时间。调整 --window-ms、--hold-ms、--loss-db 和 --gate-dbfs 可检查瞬态或较轻衰减。窗口越短，越容易对安静素材误判。active_frames 表示通过静音门限的帧数。

试听取未去直流的原始 L/R 算术平均，保持采样率，舍入为 PCM16。--pad 是两端上下文秒数，遇文件边界截断。直接指定时间将四舍六入五成双到最近采样帧。按报告输出时校验源 WAV 的 SHA-256。新输出先在同目录完成写入，再发布；默认拒绝覆盖，可加 --force 替换既有输出。错误输入或失配报告返回状态 2。

程序衡量整窗的能量变化。音色、主次和具体语义仍需编辑听辨。连续事件的精度受分窗大小影响。普通 RIFF WAV 的文件大小受 32 位长度字段限制。

## 研制和验证

负责人 20261202-a9f31e / P05。[立项、需求和三个参照](evidence/proposal.md) · [V0 数值探查](evidence/v0.txt) · [真实外录扫描](evidence/robin.json) · [可执行验收](tests/test_monofold.py)

## 检查被同相背景遮盖的频段

`python3 monofold.py scan examples/masked.wav --band-hz 1200 1600 -o band.json` 找到 0 至 1 秒的损失。试样由较响的 200 Hz 居中音和较轻的 1400 Hz 反相音叠加。宽频扫描返回零个事件；同一段音频在目标频带损失约 86 dB。每个窗用同一组实数 DFT 频点投影左右声道，边界频点计入，随后计算带内 Mid/Side 能量。窗宽决定频率分辨率，非周期信号会有频谱泄漏。试听始终导出原始素材的全频单声道平均，以便与实际节目对照。[宽频与带内证据](evidence/masked-band.json) · [版本记录](evidence/iterations.md)

[独立评审、修正情况与最终复验](docs/review.md)
