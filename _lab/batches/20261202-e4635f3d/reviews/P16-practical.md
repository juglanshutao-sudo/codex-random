# P16 独立实用评审 · 扇区声路

评审者为 Codex 任务 `/root/mediaengine`。冻结提交 `5b35ce72acbd`，独立副本 25 个文件的 Git blob 与冻结树一致。Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0、FFmpeg 7.1.5。水平阵列的 PCM、箱位与缺口策略得到独立数值复验。同一接线表在导出和核查入口的处理不一致，进场依赖的轨迹表还缺少成品核验。

## 进场前的两次试排

在项目目录执行 `python -B vbap.py render examples/boxes.csv examples/lap.csv examples/cue.wav full`，再以相同三个输入运行 `python -B verify.py examples/boxes.csv examples/lap.csv examples/cue.wav full`。ffprobe 读取 PCM16、24 kHz、5 声道、5.600000 秒，声道布局为 unknown；必须按 channels.csv 的 1–5 通道 SL、RR、FR、C、FL 送至相应接口。渲染及独立矩阵回读均得 134400 帧，PCM 最大差 0 LSB。输出条件足以反推位置的 117560 帧中，最大方向误差 0.13531°。

用 `inspect examples/boxes.csv --omit RR` 得 SL 94° 到 FR 317° 的 223° 缺口。用相同输入加 `--omit RR` 渲染到 hole，默认策略在第 0 帧、145° 处报错，目录不存在。再加 `--on-gap mute` 对同一目标重试，在缺口的两个角度端点保留单箱命中，静音总数精确为 86399，区间为 [0,67200)、[115201,134400)。RR 通道 RMS 为 0；其余四箱仍占原文件位置。重开该导出的核查结果仍是 0 LSB。

独立构造 1 秒、8 kHz、样本值 ±20000 交替的单声道 PCM，箱位 CSV 按 3/P/90°、1/M/−90°、2/F/0° 排列。以 0、0.25、0.5、0.75、1 秒依次走 −45°、0°、45°、90°、0°，执行 `vbap.py render mine.csv key.csv constant.wav mine --trace-step 1`。SciPy 重读结果在帧 0、2000、4000、6000 分别为 (−14142,−14142,0)、(0,−20000,0)、(0,−14142,−14142)、(0,0,−20000)。这四个手算点同时检验等功率对分、单箱、文件接线顺序及交接。轨迹表有 8000 行数据，帧 4000 标 F|P，两个系数均为 0.707106781。将轨迹改为 170° 至 190°，跨正反 180° 的整个弧处于这套三箱的缺口。默认拒绝，显式静音重试则交付 8000 帧全零和区间 [0,8000)。

两份发行的五通道 WAV 均经 `SDL_AUDIODRIVER=dummy ffplay -nodisp -autoexit -hide_banner -nostats` 走到终点。环境没有物理声卡或已校准的五箱，无法给出声像主观定位或现场接缝听感。播放器的自动布局推断也不能替代离散接线表。

## 可复现的交付差距

1. 把示例 1 号箱行改为 `1, SL ,94`，运行正常 render 后，用同一原始文件运行 verify。导出成功，成品通道写为 SL；核查却报 `exported channel map differs from supplied layout / disabled list`。渲染器剥掉箱号空格，核查器保留空格。复验需要同一套导入约定贯穿 inspect、render、omit、verify，并给出包含空格和正常箱号的端到端算例。
2. 将 full 复制为另一目录，只保留 trace.csv 表头，其他文件原样，verify 仍返回 0 LSB 和正常退出。README 准确列出了 PCM、RMS、缺口、清单的检查项，但使用者会凭这一成功结果拿着空轨迹表定位过箱动作。建议检查期望采样号及末帧、状态、启用箱号、展开角和增益。复验应拒绝删行和改写增益，完整文件照常通过；若核查只保证部分文件，应在核查输出直接点名其范围。

## 参照

- Pulkki 的 AES 摘要提出任意布置的扬声器以向量基作二维、三维幅度声像。本作的 ±45° 手算点和实测读回对应二维水平情况，真实感知精度仍须听音实验。[AES · Pulkki 1997](https://aes.org/publications/elibrary/elibrary-page/?id=7853)
- Csound 的 vbaplsinit 把维数、箱数、各方向用于初始化，可衔接实时演奏。本地 CSV 为每个输出保留硬件编号，适合离线装台和记录掉箱后的覆盖；没有实时时间表。[Csound · vbaplsinit](https://csound.com/docs/manual/vbaplsinit.html)
- SuperCollider 的 VBAPSpeakerArray 按位置计算二维配对或三维三元组，并给出非等角五箱实例。此作另导出可拆解的实际 PCM 和 CSV，轨迹表完整性直接影响现场复查。高度维仍超出本作范围。[SuperCollider · VBAPSpeakerArray](https://doc.sccode.org/Classes/VBAPSpeakerArray.html)
