# 节目响度交接

后期交付前，把节目、语言音轨及各自的验收目标列入清单。运行后，交接人员打开 `exceptions.csv`，按节目日期和轨名找到需补交或重混的原件。可直接试听 [八秒钟的 Harbor Radio 台标](examples/media/harbor-ident.mka)，查看 [已运行的逐轨账表](evidence/v3-handoff/tracks.csv) 和 [退回清单](evidence/v3-handoff/exceptions.csv)。

## 运行

需要 Python 3.10+、同一发行版的 FFmpeg 和 ffprobe，FFmpeg 须包含 loudnorm、astats、aresample、asetnsamples 与 ametadata。下列命令从本项目目录运行。正式核对仅需标准库和上述两个二进制。无需联网。

```bash
python3 ledger.py examples/delivery.csv examples/profiles.json delivery-qc
```

输出目录须为新目录。退出码 0 表示全批通过，1 表示报告已生成且含需复核项，2 表示输入、环境或写盘失败。示范批次预期退出 1。交接包分为可供表格软件打开的 `tracks.csv`、`exceptions.csv` 、定位复听区间的 `peak-events.csv`，以及保留实测输入指标、原媒体与两份配置 SHA-256 的 `ledger.json`。原媒体仅供读取。再次运行时给另一个输出名，保留前次结果以供对账。

## 编制本批清单

复制 [delivery.csv](examples/delivery.csv) 和 [profiles.json](examples/profiles.json)。每行代表一项交付约定。同一素材可按不同播放方式分别核对。

| 列 | 含义 |
| --- | --- |
| programme、date、track | 节目名、YYYY-MM-DD 交付日期、供人辨识的轨名 |
| file | 本地文件，路径相对清单所在目录，也支持绝对路径 |
| audio_index | 从 0 起的**音频序号**，略过视频与字幕。账表另记容器中的实际 stream_index |
| language | 可选，填与容器一致的语言标记，如 eng。填写后，缺标或错标均需复核。工具只能核对标签 |
| profile | profiles.json 中的配置名称 |

每个配置指定目标 `target_lufs`、双侧容差 `tolerance_lu`、真峰值上限 `max_dbtp`、单声道双扬声器播放开关 `dual_mono`。例如 −23 ±0.5 LUFS、最高 −1 dBTP；这是样例交付合同。门限相等可通过。LRA 以 LU 记录供参考。单双声道解释取决于交付合同，单声道声音按双路同播测得的积分响度通常约高 3 LU；多声道采用输入布局。确定上限时应考虑接收方的工作流和后续转码。

| 示例结果 | 实测 | 交接决定 |
| --- | --- | --- |
| 英语播报，原生单声道 | −23.01 LUFS，−10.66 dBTP | 通过 |
| 同一轨，双路同播配置 | −19.99 LUFS，−10.66 dBTP | 按另一目标通过 |
| 音乐轨 | −43.48 LUFS | 退回检查混音推子 |
| 第三条约定音轨 | 容器内只有两条 | 补交或更正轨号 |
| 数字零与低电平音 | 前者没读到非零样本，后者实测 −79.99 dBTP | 分别标记 DIGITAL_SILENCE 和 BELOW_GATE_OR_SHORT |
| 瞬态校验轨 | −22.79 LUFS，−0.01 dBTP | 综合响度在容差内，仍因峰值退回 |

数字零由解码样本统计佐证，其他无法形成综合响度的原因包括绝对门限和不足一个积分响度测量块。配置、文件、探测或解码错误会保留原行上下文。缺值在 JSON 表示为 null 或省略，CSV 留空。判据使用当前 FFmpeg 输出的小数精度，在边界附近请结合交付方计量设备复核。

## 复交时发现同名替换

首次运行对每个实际输入文件按块计算一次 SHA-256，同文件多轨共享这次读取。以清单 `file` 字段与上一份账表逐项匹配。同名文件字节变化会记录 `SOURCE_REPLACED`、新旧摘要，并对新音频重新测量。只修改容器标签或重新封装也会改变摘要。改名、清单路径写法不同以及 V1 旧表没有摘要的项目会显示 `no_prior_identity`。它只表示缺少可对比的旧身份。以下命令会用已发布样例演示相同源文件的复交。

```bash
python3 ledger.py examples/delivery.csv examples/profiles.json redelivery-qc --previous evidence/v2-handoff/ledger.json
```

交接前再次核对文件设备号、inode、长度、修改和状态变更时间。发现运行中变动时，以 `SOURCE_UNSTABLE` 标记并丢弃受影响行的测量。建议在媒体拷贝结束后启动。本地稳定文件是测量前提，检测依据是文件系统元数据。报告生成后可用 `sha256sum` 将收件副本与账表摘要核对。

## 从峰值退回单跳到复听区间

[峰值事件表](evidence/v3-handoff/peak-events.csv) 中可直接找到轨道、声道及复听起止秒。例如样例把 2 毫秒短峰定位到第 1 声道的 **2.000 至 2.100 秒**。区间为轨内首个解码样本起算的左闭右开时间，声道从 1 起数。视频时码、流的容器起始偏移和时间戳间断均不投影到此时间轴。

判定整轨是否退回采用 loudnorm 的全节目输入真峰值。对这些超峰轨，程序连续重建 192 kHz 浮点波形，每 100 毫秒测量各声道窗口峰值，最后一窗按实长处理。相邻超限窗口合并，记录所涉声道、最高局部读数及最强窗口的起点。窗口的覆盖范围由测量得出；实际超限采样可能只占其中极短一段。不同重建滤波器和读数舍入可导致整轨与局部估计存在差异；JSON 给出两者偏差，局部扫描无交叉时记 `no_local_crossing`，失败时记 `scan_error`，两者均保留原整轨退回判定。此扫描仅随整轨超峰触发。

一个实际的错误定位方法是将保留历史最大值的元数据逐帧与阈值比较。实测本例 2.2 秒时，FFmpeg ebur128 的累计真峰值仍显示幅度 0.999；同一窗独立重置的重建峰值已回到 −20.00 dB。另一个校验片段右声道含三次真峰值超限，原始采样最大值只有 −3.27 dBFS。程序正确列出三处复听区间，最后一窗截止于 1.037 秒。复现与读数见 [对照实验](evidence/trace-experiments.json)。

## 素材与复现

八秒台标由原创 16 个音符、衰减包络和原创英文播报合成。音乐与播报是两个不同混音；主轨有语音，另一轨为纯音乐（标签 zxx）。内置的静音、极弱音、2 毫秒高电平片段均为程序信号。所有生成参数和英文原文见 [make_examples.py](make_examples.py)。生成器另需 FFmpeg 的 flite / slt 声音；使用现成素材时无需此滤镜。样例为合成材料，未包含客户现场录音。

```bash
python3 make_examples.py regenerated
python3 ledger.py regenerated/delivery.csv regenerated/profiles.json regenerated-qc
python3 -B -m unittest discover -v
python3 -B verify_release.py
python3 reference_check.py
```

最后一项独立调用系统 libebur128，共用原始 PCM 对照 FFmpeg 的 loudnorm 输入字段。Linux Debian 可用 libebur128-1。测过 Python 3.12.14、FFmpeg 7.1.5、libebur128 1.2.6。报告记录本机版本；不同构建的读数和压缩文件字节可能有微小差异。证据见 [原始三级信号对照](evidence/v0-crosscheck.json) 和 [完整交接 JSON](evidence/v3-handoff/ledger.json)。

## 需求依据、参照与边界

- EBU R 128 v5.0 的发布页给出 −23 LUFS、响度范围和最大真峰值三个交付描述量。节目验收具有公开技术依据。把多条语言轨映射到各自合同并出具退回理由，是本项目的工作流推断，尚无客户访谈数据。[EBU R 128](https://tech.ebu.ch/publications/r128)
- 实际查阅 FFmpeg 的 loudnorm 文档、本机滤镜帮助并运行输入测量。取 input_i、input_tp、input_lra，归一化结果仅作为附带原始输出保存；输出直接送入 null。未验证每一种浮点、多声道布局及解码器。[FFmpeg loudnorm](https://ffmpeg.org/ffmpeg-filters.html#loudnorm)
- 查阅 ffmpeg-normalize 的功能页，已有成熟的多文件和可选音轨批处理、双遍归一化。本项目的覆盖点是按期交接、合同目标、缺失约定和退回列表，对交付音频的修改由制作方完成。本次未运行该项目。[ffmpeg-normalize](https://slhck.info/ffmpeg-normalize/)
- 查阅 libebur128 说明并运行其 C API 独立测量两个幅度及数字静音。0.04 LU 的单音差值支持当前读数解析；这些校验信号不足以代替 EBU 认证测试。[libebur128](https://github.com/jiixyj/libebur128)

本项目自编代码、台词、曲谱及交付样例按 MIT 许可，见 [LICENSE](LICENSE)。系统 FFmpeg/ffprobe 的许可取决于其编译配置；实测 Debian FFmpeg 构建采用 GPL，libebur128 为 MIT，Flite 及其声音有各自上游条款。此目录不分发这些二进制。处理实际交付时使用经过许可的本地素材。
