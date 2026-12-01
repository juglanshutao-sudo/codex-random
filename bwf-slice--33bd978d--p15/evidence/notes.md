# 需求、参照与验收记录

## 从录音台到剪辑台

2026-12-01 查阅了 Sound Devices 针对 7 系列录音机的支持记录。厂商实际测试过哪些软件读入硬件生成的 cue，并解释了有的软件把标记保存在工程时间线上。该记录标注更新于 2019-04-02，只能说明当时记录的真实交接问题。我们的推断是，录音师可以先交付带原时间参考的独立音频，以减少逐个寻找文件内标记的操作。此处未做用户访谈，也未实测今天的商用 DAW。[Software Applications Supporting Markers and Cues](https://www.sounddevices.com/software-applications-supporting-markers-and-cues/)

| 参照和实际查看内容 | 采用的标准 | 核对到的差距 |
| --- | --- | --- |
| EBU Tech 3285 v2，阅读 bext 固定结构、TimeReference 与响度字段 | 以完整的 64 位采样帧计数表达第一帧；缩短音频时不能沿用整卷响度 | 实施平移并用 FFprobe 读回进位后的数值；未做认证或响度重测。[规范](https://tech.ebu.ch/docs/tech/tech3285.pdf) |
| BWF MetaEdit CORE，阅读按文件交换的 CSV/XML 字段 | 每个文件可核对原始样本数；避免只显示毫秒 | 用 JSON 连接边界、时钟和 PCM 校验；本工具没有实现 CORE 导出或完整的 FADGI 检查。[字段表](https://mediaarea.net/BWFMetaEdit/core_doc_help) |
| FFmpeg / FFprobe，实际转制、逐文件读取元数据和解码 PCM | 用另一套实现判断产物是否能读和复原 | 实测只及 FFmpeg 7.1.5；6 声道 WAV 转制未写回源 cue，验证脚本在保留原帧率的前提下额外复制 cue 和标签。[FFprobe 手册](https://ffmpeg.org/ffprobe.html) |
| Microsoft WAVEFORMATEXTENSIBLE，阅读 cbSize、有效位、通道掩码和 SubFormat | 通过 PCM GUID 核对扩展格式，按容器位宽切分，保留声道描述 | V3 支持六声道 24 位录音及 20-in-24 单元测试。[结构定义](https://learn.microsoft.com/en-us/windows/win32/api/mmreg/ns-mmreg-waveformatextensible) |

## 迭代

| 阶段 | 要解决的问题与实际改动 | 实测结果 | 遗留问题 |
| --- | --- | --- | --- |
| V0 | 单独在可解码的带标记录音上改写 bext 两个 32 位字，通过 FFprobe 独立读回。 | 4,294,935,296 加 96,000，得到 4,295,031,296，高字从 0 变为 1。[脚本](spike.py) · [输出](v0.txt) | 只验证时钟，不构成分段交接。 |
| V1 · 9b7a120 | 实现 RIFF 遍历、cue 排序与成组、逐帧导出、布局保存、音频哈希和重组。 | 3 段，205,126 帧，逐段独立解码后 410,252 字节相同，重组母带 411,070 字节相同。[输出](v1.txt) | 审查发现清单标签与分段 BEXT 描述虽被改写，校验仍能通过。 |
| V2 · 005729e | 校验器从只保存前后缀的布局文件寻址原始元数据，重新构造每段的规范文件头、标签和时间，与待验文件逐项比较。 | 独立审查者使用新归档分别改写清单全局标记、单段标签、分段描述，均退出 2；恢复后同一包通过。奇数字节和源填充仍可还原。[独立复验](independent-review.md) | 只支持格式标签 1，实际多声道 FFmpeg 文件报错。 |
| V3 | 对同一个带 cue 的 5.1 样带作前后比较。新增 PCM 子格式识别、有效位与声道布局校验；原 `fmt ` 字节始终保留。 | 005729e 读取该文件退出 2，报“expected integer PCM format tag 1”。V3 读为 6 声道、24 位、掩码 0x3f。3 段重新解码后全部 3,692,268 PCM 字节相同，重组哈希 f2b4c686…5fb244f。[复现实验](verify_audio.py) · [原始结果](v3.txt) | 尚未采集硬件生成的 RF64 或商用工作站回读结果。 |

实验使用 Python、struct、hashlib、unittest、FFmpeg 和 FFprobe。单声道验证文件的音效来自 Freedesktop 音效包；多声道样本由同一源按不同增益映射到各通道，专门用于暴露声道交织或通道掩码错误。FFmpeg 音量检测记录 205,126 个样本，平均 −27.5 dB，峰值 −3.1 dB。独立解码和字节比对支持音频无损结论。尝试在当前沙箱播放时 PulseAudio 拒绝写入，工具也未提供可听输入，因此没有记作主观试听。[素材与授权](../examples/LICENSE-AUDIO.md)
