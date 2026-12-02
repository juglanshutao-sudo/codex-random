# FLAC Cuesmith · 轨内刻度

从整碟 FLAC 的原生 CUESHEET 中读出每个索引的样本位置。表中同时列出轨道起点、索引相对位移、文件内的绝对位置和精确秒数。可用于移交切轨清单，或检查带隐藏开场音轨的归档。

```sh
python3 cuesmith.py examples/two-pulses.flac
python3 cuesmith.py --json examples/two-pulses.flac
python3 cuesmith.py --json - < examples/two-pulses.flac
python3 -B -m unittest discover -s tests
```

Python 3.8+，标准库即可运行。程序以只读方式顺序扫描原生 FLAC 元数据，读到最后一个块即结束。音频 CRC、PCM 内容及其 MD5 校验需使用解码器。

## 读表示例

原创新制的四秒钟双音脉冲位于 [examples/two-pulses.flac](examples/two-pulses.flac)。第二轨起于 88200，INDEX 01 再前进 11760 个样本，得到 99960，即第 34/15 秒。其前的 INDEX 00 属于第二轨的前间隙。导入编辑器时使用 Stream sample 列。CD lead-in 处于文件时间轴以外，无须累加。计数单位为每声道的采样位置，立体声也按 44100 个位置每秒计。末行 OUT 是结束边界，比较对象为 STREAMINFO 的总采样数。总数为零表示未知。

## 输出和诊断

CLI 通过退出码区分可用索引（0）、结构或时间线错误（1）、命令或文件访问错误（2）和缺少原生索引块（3）。JSON 保留轨号、ISRC、预加重、音轨类型、字节位置及诊断码。字节位置从文件开头以零计数。支持非 CD 的位置标记，最后一轨须为 255。可选的 Vorbis Comment 文本标签和外部 .cue 属于不同输入格式。时间线检查将乱序、跨轨索引和已知总长不一致报告为移交错误。归档片段可能有意保存原盘时间线，请结合来源判断。

## 参照与需求

- RFC 9639 §8.2、§8.7 给出 STREAMINFO 的位宽、未知总长、两层位置坐标和 lead-out 的轨号。解析器据此读取大端字段并保留整数。[RFC 9639](https://www.rfc-editor.org/rfc/rfc9639.html#section-8.7)
- libFLAC 的合法性函数在 CD 模式检查 lead-in、588 样本对齐和递增索引。演示另用安装的动态库实际读取并核查其 CD 子集。[libFLAC 源码](https://github.com/xiph/flac/blob/master/src/libFLAC/format.c)
- CUETools 的 AccurateRip 工作流解释了丢失首轨 INDEX 00 和数据轨线索带来的识别差异。两首轨道都保留 INDEX 00，便于在导出前检查开头的实际内容。该工作流说明存在归档需求，未做用户访谈。[CUETools](https://cue.tools/wiki/CUETools)
- metaflac 的文档区分导入原生块和将整张 CUE 作为文本标签保存，并提供向刻盘软件导出的命令。这影响本工具的缺块判断与机器可读交付设计。[metaflac 文档](https://xiph.org/flac/documentation_tools_metaflac.html)

## 复现

```sh
python3 tools/make_demo.py
python3 tools/probe.py
```

前者需要 FFmpeg，后者需要 FFmpeg、ffprobe 和可加载的 libFLAC。探针用参考库读取元数据，通过 FFmpeg 解码全部样本，核对 STREAMINFO 中的 PCM MD5。运行记录见 [V0](evidence/v0.txt) 和 [V1 定位表](evidence/v1-table.txt)。

## 向编辑器移交区间

```sh
python3 cuesmith.py --csv examples/two-pulses.flac > regions.csv
ffmpeg -i examples/two-pulses.flac -af atrim=start_sample=99960:end_sample=111720 track2-index01.wav
python3 tools/verify_regions.py
```

每行给出一个左闭右开区间。后一索引或下一轨的起点决定 `stop_sample`，最后一个索引止于 lead-out。CD 的 `cd_file_msf` 采用文件内的分、秒、帧（每秒 75 帧）。非 CD 数据的该列为空；有采样率时仍提供精确的有理数秒。CD 的 INDEX 00 标为 `pregap`。一旦遇到错误，CSV 模式在标准错误上指出原因，标准输出为空。重定向时请选用新文件名，shell 会在启动程序前打开目标。

演示的五个区间依次切出 5880、82320、11760、11760 和 64680 个样本。用 FFmpeg 按导出的每对整数边界分别裁切，再拼接，得到与整段解码逐字节相同的 PCM。[可直接使用的 CSV](examples/regions.csv) · [解码核查记录](evidence/v3-pcm.txt)

## 验证范围

规则层检查已识别的 STREAMINFO 与 CUESHEET 字段、保留位、CD 子集和轨号。移交层额外要求索引和轨道起点严格递增、首索引位于轨道起点、每个索引在本轨区间内，已知总长与 lead-out 一致。通用非音频数据可用零采样率，其时间值输出为空。音频帧的存在、解码完整性和 MD5 由使用者另行验证；正常审计不会读取负载。[独立审查](docs/review-p08.md) · [阶段记录](docs/iterations.md)
