# Splicemark · 同期录音样本对齐

现场声音编辑常收到提前开机的吊杆录音和稍后开机的立体声录音。若录音机共用时基，BWF 文件里的第一个样本时码就足以把它们摆到同一条时间线上。Splicemark 输出一份按输入顺序排列通道的多声道试听 WAV，以及一份可逐样本核对补零、裁切与来源的 JSON 清单。

**先听示例**　[三声道交集试听](demo/overlap/audition.wav) · [输入录音](demo/inputs/) · [声道与区间](demo/overlap/map.json)。录音 A 的打板脉冲位于第 12000 帧，录音 B 的两个声道位于第 5497 帧。试听文件的三个声道都在第 5497 帧打板。

## 使用

已在 Linux / Python 3.12.14 上运行。工具离线，只有 Python 标准库依赖。从本目录运行命令，输出目录须为新目录。

```sh
python3 splicemark.py plan --mode union demo/inputs/boom.wav demo/inputs/room.wav
python3 splicemark.py assemble --mode union -o edit demo/inputs/boom.wav demo/inputs/room.wav
python3 splicemark.py assemble --mode intersection -o common demo/inputs/boom.wav demo/inputs/room.wav
python3 splicemark.py verify common demo/inputs/boom.wav demo/inputs/room.wav
```

- **union** 从最早样本到最晚结束，保留每台录音机的全部录音。某来源尚未开始或已经结束时，该来源对应的声道填数字零。先用 plan 检查相距较远的文件会产生多大的声音文件。
- **intersection** 只取全部录音机同时录音的半开区间。若两个边界恰好相接，共同区间为空，命令报告错误。
- 每份源文件可以有多个声道。输入顺序决定输出声道分组，组内保留原始顺序。可在 DAW 中展开 audition.wav 的声道试听。通道没有被混音或归一化。
- map.json 的 channels_out 从 1 计数。样本帧位置从 0 计数，区间右端排除。offset_from_output_start 为负表示该来源提前开始。source_frames_used 和 output_frames_used 分别给出来源与输出的对应区间。
- 可重新生成两份测试输入。运行 `python3 make_demo.py new-inputs`。样本由正弦函数与规定位置的脉冲合成。源码、证据与合成素材的许可见 [LICENSE](LICENSE)。

## 移交前复核

打开已导出的目录，按组装时的声道顺序指定原始录音。文件可以移到新目录，须保留文件名。成功退出为 0，标准输出是 JSON，可重定向保存。

```sh
python3 splicemark.py verify demo/overlap demo/inputs/boom.wav demo/inputs/room.wav
```

verify 从原始 BWF 重新计算每个时间区间与声道号，核对清单和输出 WAV 的帧数、位深、采样率、时码。然后逐块拆解导出声道，按原始时钟独立寻址，比对每一个使用的 PCM 字节以及补零区域，最后核对整段 PCM 摘要。报告列出各来源选用区间及其各自 SHA-256。示例中吊杆选取 [6503,39503)，立体声选取 [0,33000)；两者都在导出文件中覆盖 33000 帧。

若声道值不符，命令以 2 退出，指出输出帧号、声道号、对应来源帧或补零。核验覆盖所选声音与清单中定义的摆放信息。交集以外的录音以及来源的其他 RIFF 私有块不参与该核验。报告可对照留存原件再次生成。

assemble 在目标目录的同级隐藏临时目录完成两份文件，再执行系统提供的排他式目录重命名。目标出现时，两份产物均已关闭。已存在的目录（含空目录）会受到保护，同名并发组装只有一份能够发布。强制终止可能留下形如 `.edit.staging-*` 的未完成目录；相同命令可直接重试，确认先前进程终止后可移除其临时目录。并发、进程中断与重试已在 Linux 上实测，断电持久性未测。缺乏排他重命名支持的系统或文件系统会返回错误。

## 时基与格式

程序在 RIFF 块表中查找 fmt、bext、data，处理奇数长度块的对齐，检查长度、数据帧整除、日期、时间及采样格式。TimeReference 是从午夜算起的 64 位无符号样本帧数。同采样率下，每份文件的起点是本地日序数 × 86400 × 采样率 + TimeReference。OriginationTime 是独立的记录字段，仅作格式校验和来源记录。输出起始日期、起始样本时码写回新 WAV 的 bext。该衍生文件的 origination time 按输出首帧所在整秒填写。

使用前应确认同一采样时钟、相同的时码模式，且每个文件的 origination date 确实对应录音第一帧所在的本地日期。轴上每个日历日按 86400 秒处理，支持跨午夜。缺少时区、夏令时回拨、rec-run 重用时码、漂移或错误的设备日期，均无法仅靠首帧时码消歧。工具适用于同一次同步录音；要检验声学同步，可在各声道核对打板脉冲。

支持经典小端 RIFF/WAVE 的整型 PCM16、24、32 和等有效位数的 extensible PCM。所有来源须有相同采样率、位深和有效的 bext v0–2。输出为带 bext 和零扬声器掩码的 extensible PCM WAV，保留所选区间的实际 PCM 字节，源文件的私有元数据仍保存在源文件内。RF64、压缩、浮点、重采样和时钟漂移校正超出当前范围。输出超过经典 RIFF 大小上限会在写入前报错。

## 需求与三个参照

2026-12-01 实际阅读了以下材料。没有操作硬件或运行 Ardour。

| 资料与现场依据 | 对这份实现的约束、比较与验收 |
|---|---|
| [Sound Devices 的现场前后滚录音案例](https://www.sounddevices.com/time-code-overlap-in-rec-run-with-file-based-recorders/) 展示录音机先于摄影机开录、晚于摄影机停录，后期需处理重叠。 | 本项目推断声音编辑需要一种轻量的逐样本试听交付方式。union 保存前后滚，intersection 产生共同区间。合成样本验证两套输出及时间位置，未进行真实硬件测试或用户访谈。 |
| [EBU Tech 3285 v2 §2.3](https://tech.ebu.ch/docs/tech/tech3285.pdf) 定义日期、时间、64 位 TimeReference。 | 用高字非零的实物格式文件检查读写，ffprobe 对输出给出同一计数。侧重读取时码与派生试听，不宣称完整实现 EBU 全部附属规范。 |
| [Ardour Import Dialog](https://manual.ardour.org/adding-pre-existing-material/import-dialog/) 提供按源文件时码摆放、通道映射和重采样选项。 | plan 显示来源到声道和时间线的映射。结果是可以重新打开的多声道 WAV；要求输入采样率同一，以维持整数样本一一对应。 |

[Sound Devices 对字时钟与时码源的说明](https://www.sounddevices.com/702t-744t-digital-inputs-and-time-code/) 阐明同名义采样率仍可能产生漂移。此处演示和验证的是嵌入时码所给出的样本摆位。

## 证据与复现

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v
sh evidence/probe.sh
ffprobe -v error -show_entries stream=codec_name,sample_rate,channels,duration_ts:format_tags=time_reference,date,creation_time -of json demo/overlap/audition.wav
```

V0 用 FFmpeg 7.1.5 生成 96 kHz PCM24 BWF，13:30 开始。FFprobe 和独立读取低高字的探针都得到 4665600000。V1 完成 plan、两套 assemble、流式交错、错误检查、产物与来源清单。[探针原始结果](evidence/v0.txt) · [测试结果](evidence/v1-tests.txt) · [各声道打板位置](evidence/v1-slate.txt) · [输出格式独立解析](evidence/v1-ffprobe.json)。

V2 复现了独立评审指出的两个问题。根据实际 WAV 头布局计算的最后可容纳并集为 1073741656 个四字节样本帧。系统调用确保整套文件排他发布；测试在写至 1 MiB 时强杀进程，再以相同命令成功重试。[V2 测试记录](evidence/v2-tests.txt) · [改进与复现步骤](evidence/release-notes.md)。

V3 增加离线 verify，能复核旧版已经交付的样例。16 项测试包括闰日午夜后第二块缓冲区的损坏定位，也包括修改导出音频后同时更新清单摘要的情形。另用 FFmpeg 独立裁切原件，两段 PCM 的 SHA-256 均与 verify 相同。[源样本核验报告](evidence/v3-demo-verification.json) · [FFmpeg 独立摘要](evidence/v3-ffmpeg-source-hashes.txt) · [V3 测试记录](evidence/v3-tests.txt)。

项目编号 20261201-c1d9afb7-P06，负责人 /root/p06。原先的 CUE 选题在登记阶段与已接受的项目重合，时间帧试验记录保存在 [选题记录](evidence/prior-claim.md)。本目录交付 BWF 对齐项目。

[独立审查、版本与复验结果](REVIEW.md)
