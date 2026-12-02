# Runfold · 需求与验证记录

## 立项

2026-12-01 查阅了三类直接材料。BWF MetaEdit 的问题记录说，多次需求访谈都提到查看 cue；随后用户提供真实文件、提出表格式校订和导入需求。FADGI 展示了 Smithsonian 对音频工作站、录音机和外置标签文件的对比，也列出美国国会图书馆的 WAVE 与配套 XML。国会图书馆的项目记录描述了将内嵌标签用于公共注释的实验。这些资料说明有具体的工作流程；轻量命令行、整数帧工作单和只写派生文件是本项目的设计判断。[原始 issue](https://github.com/MediaArea/BWFMetaEdit/issues/107) · [FADGI 样本说明](https://www.digitizationguidelines.gov/guidelines/digitize-embedding-AAsamples.html) · [LC AudiAnnotate 实验](https://blogs.loc.gov/thesignal/2022/08/collaborations-with-embedded-audio-metadata-reusing-cue-chunk-data-for-iiif-web-annotations/)

承诺完成「检查 → 导出 → 改动预览 → 保存新 WAVE → 重开」工作流程。首要难点是保留不识别的块/填充、区分缺失与空标签、处理 ID 和同一帧的多声道样本。与库中声音合成或声学实验的区别在于处理现存容器的结构元数据。设计取舍为独立 Python CLI，沿用原始块布局。选择完整源散列避免套用到同名不同录音。验收依据为重开后标记与校订单一致、音频逐字节不变、未改块保留原始编码、无编辑输出逐字节相等、错误输入不产生结果。

## 三个源码参照

| 实际查阅 | 对本项目的作用与差距 |
| --- | --- |
| [BWF MetaEdit cue 源码](https://github.com/MediaArea/BWFMetaEdit/blob/5b7f3d20167092ff63dcbb5004e8dae2e88a86ea/Source/Riff/Riff_Chunks_WAVE_cue_.cpp)、[labl 读取器](https://github.com/MediaArea/BWFMetaEdit/blob/5b7f3d20167092ff63dcbb5004e8dae2e88a86ea/Source/Riff/Riff_Chunks_WAVE_adtl_labl.cpp)、[许可](https://github.com/MediaArea/BWFMetaEdit/blob/5b7f3d20167092ff63dcbb5004e8dae2e88a86ea/License.html) | 读过字段布局、ID 关联和校验。上游致力于公共领域并附宽松许可及组件许可。Runfold 只编辑标记位置和主要标签，行业全套元数据、XML 交换和规范检查仍属上游的范围。 |
| [libsndfile 的 cue 读取测试](https://github.com/libsndfile/libsndfile/blob/396a715daeae7316f047ee220b364ab983b66df4/tests/cue_test.c)、[WAVE LIST 读取器](https://github.com/libsndfile/libsndfile/blob/396a715daeae7316f047ee220b364ab983b66df4/src/wavlike.c)、[LGPL 2.1](https://github.com/libsndfile/libsndfile/blob/396a715daeae7316f047ee220b364ab983b66df4/COPYING) | 读过 count/GET_CUE 与 adtl/labl 分支。对照其按 ID 取回标记的能力。Runfold 提供原块保存契约，音频编解码和多容器支持仍由音频库承担。 |
| [Mutagen RIFF](https://github.com/quodlibet/mutagen/blob/48b3463d0ed70ba2b797ac9cc83983066ecf076a/mutagen/_riff.py)、[容器与填充](https://github.com/quodlibet/mutagen/blob/48b3463d0ed70ba2b797ac9cc83983066ecf076a/mutagen/_iff.py)、[GPL](https://github.com/quodlibet/mutagen/blob/48b3463d0ed70ba2b797ac9cc83983066ecf076a/COPYING) | 实际检查过字节序、LIST 分类、奇数长度对齐和调整长度。相关源文件声明 GPL-2.0-or-later。Runfold 专注新建派生文件和逐块校验，未实现通用标签模型。 |

以上均为阅读与设计参照，未复制其实现或依赖库。示例 PCM 和测试元数据由本项目生成。外部录音仅用于本地核验，未收录。本项目通过官方文档、上游源码、Python 标准库和 FFmpeg 的独立读取得到证据。[FADGI 第三版](https://www.digitizationguidelines.gov/audio-visual/documents/BWF_Embed_Guideline_v3_2021.pdf) · [Audacity 标签格式](https://manual.audacityteam.org/man/importing_and_exporting_labels.html)

## 验证现场原始文件

从 issue 的[原始附件](https://github.com/MediaArea/BWFMetaEdit/files/5538229/FADGIMarkerFiles.zip)下载到本地工作目录，执行以下命令。脚本固定四个文件的 SHA-256，在临时目录测试，不解压外部路径名。结果保存在 [field-results.json](evidence/field-results.json)。

```sh
python3 evidence/check_corpus.py FADGIMarkerFiles.zip
```

## 迭代

| 轮次与目的 | 实际变化 | 可核实结果 | 遗留 |
| --- | --- | --- | --- |
| V0 检验不重编码能否保留奇数块与音频 | 8 帧 RIFF 实验生成两个只改一字节标签的文件，按块读取原始填充和音频散列 | 修改前后 JUNK 填充均为 0xa5，音频 SHA-256 均为 `8a851ff82ee7048ad09ec3847f1ddf44944104d2cbd17ef4e3db22c6785a0d45` | 完整容器操作、错误路径及现场样本待核实 |
| V1 完成校订全流程 | 加入 CLI、整数帧和范围验证、原块复制、散列绑定及无覆盖发布。交叉测试发现 FFmpeg 7.1.5 在遇到第一个非 labl 子块后可能漏报其后的标签，于是把新增标签放在 adtl 子块之首，已有子块仍保持相对顺序 | 9 项公开入口测试通过，含 FFmpeg 保存重读。4 份外部样本均逐字节往返，两份有标准 cue 的样本改名后 FFmpeg 与 Runfold 读数一致 | 需独立审查；不同 WAVE 应用的私有标记语义尚无互操作保证 |

当前结果为作者实测记录。独立复验另由批次评审绑定版本。
