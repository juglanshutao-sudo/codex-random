# 资料与验证边界

查阅日期为 2026-12-01。项目为 CLI，处理目标是音频档案交接核验。日常读取使用 Python 标准库，独立验证另用了 FFmpeg 7.1.5、ffprobe 7.1.5 和 MediaInfoLib 25.04。

## 工作流依据

FADGI 的 *Sample Workflows*（页面更新于 2016-12-07）描述了两种做法。档案人员把批量文件的 CORE 信息导出为 CSV，在表格中修订后导回。馆外著录表可以将标识符一列映射至 OriginatorReference，并用 FileName 的完整路径定位所对应的录音。2021 年嵌入指南定义了广播扩展字段，在 32 字节范围内记录机构分配的标识。此处仅采用其可公开核实的工作方式，没有观察机构内部操作。[工作流原文](https://www.digitizationguidelines.gov/audio-visual/documents/workflows.html) · [2021 指南](https://www.digitizationguidelines.gov/audio-visual/documents/BWF_Embed_Guideline_v3_2021.pdf)

本项目的推断是跨目录移交时仅按绝对路径核对会带来人工逐件重新定位。可观测的改善定为让同一标识的改名件仍能在一条结果中核对字节和著录，并将标识歧义留给人工解决。演示中的一个改名和两件重号检验了这个行为。它们无法估计真实机构的改名频率、节省时长或人员采用率。

## 三个能力参照

| 参照与访问方式 | 借鉴的能力 | 本项目的实测交集和差距 |
|---|---|---|
| BWF MetaEdit，查阅官方功能页和 FADGI 的 CORE 文档说明 | 在批量档案中区分可交换著录字段与仅覆盖音频数据的摘要，提供错误数据 | 回执可定位字段和 PCM 差异。本 CLI 生成自己的只读基线，未实现批量写回、CORE 的全部列、MD5 块的验证或 FADGI 规范校验。[产品](https://mediaarea.net/BWFMetaEdit) · [CORE CSV](https://www.digitizationguidelines.gov/audio-visual/documents/core_doc_help.html) |
| libsndfile，查阅官方 sf_command 接口说明 | SFC_GET_BROADCAST_INFO 读取结构化广播扩展；SF_INFO 暴露采样和声道等技术参数 | 工具针对整数 PCM，并逐文件检查块边界，还输出跨文件身份核对。本项目没有通用读写或格式转换能力。本次对该库仅查阅文档。[API](https://libsndfile.github.io/libsndfile/command.html#sfc_get_broadcast_info) |
| MediaInfo，查阅字段文档，并执行 Linux CLI 打开 FADGI 公共样本 | 用独立工具观察采样率、位深和声道，结构化导出 JSON | 三个量均与工具的实际读数一致；本项目生成核验回执。MediaInfo 对技术字段、媒体格式和标准导出格式的覆盖更广。[字段说明](https://mediaarea.net/en/MediaInfo/Support/Fields) |

字段的字节位置、三代版本对保留空间的使用和响度定义依据 EBU Tech 3285 v2（2011-05）。[格式规范](https://tech.ebu.ch/docs/tech/tech3285.pdf)

## 独立录音样本

FADGI 发布的 `2020_FADGI_CUE_SAMPLE_0003.wav` 来自 Smithsonian Institution Ralph Rinzler Folklife Archives and Collections 的测试集，由真实 Tascam DR-100MKIII 硬件创建 cue 点。公开页面更新于 2025-02-26，录音 BEXT 内部日期为 2020-06-22。保留机构页面及原始下载地址，文件不随仓库分发。本项目没有对录音主张许可权。[来源与用途](https://www.digitizationguidelines.gov/guidelines/digitize-embedding-AAsamples.html) · [WAV 原件](https://www.digitizationguidelines.gov/guidelines/cue_sampleFiles/2020_FADGI_CUE_SAMPLE_0003.wav)

```sh
mkdir -p /tmp/bext-reference
curl -fL https://www.digitizationguidelines.gov/guidelines/cue_sampleFiles/2020_FADGI_CUE_SAMPLE_0003.wav -o /tmp/bext-reference/2020_FADGI_CUE_SAMPLE_0003.wav
python3 evidence/validate_field_sample.py /tmp/bext-reference/2020_FADGI_CUE_SAMPLE_0003.wav
```

复验脚本先校验完整源文件 SHA-256（保存在 JSON）。FFmpeg 以 packet stream copy 求出其 14,929,920 字节 PCM 的摘要。MediaInfo 和 ffprobe 均读出 96 kHz。在源文件中读到空的 OriginatorReference，因此首次导出应以 2 退出且不产生半份台账。脚本仅对临时副本填入示例馆藏号，再执行建账、改名、核验。此举模拟入藏赋号步骤。回执保存来源值、PCM 摘要、技术参数、原始错误及改名轨迹。[实测输出](evidence/field-sample.json) · [复验脚本](evidence/validate_field_sample.py)
