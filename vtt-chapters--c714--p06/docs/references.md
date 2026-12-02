# 选题依据与参照

查阅日期为 2026-12-01。需求依据来自出版与编辑工具的实际制作说明。本批未访谈出版商，也未统计市场规模。

| 一手参照 | 实际能力及使用场景 | 在本项目中的取舍 |
| --- | --- | --- |
| [DAISY 2.02 Format Specification，§2.3.4.1、§2.3.5](https://daisy.org/activities/standards/daisy/daisy-2/daisy-format-2-02-specification/) | 同一 SMIL 序列可指向多个音文件；导航跳转依靠指向片段 ID 的 URI。DAISY 成书还涉及 NCC 和文本同步。 | 保留一章跨多卷的顺序与文件内 NPT 时钟，导出稳定章节 ID 和可复查的帧坐标。限定为制作中间件。 |
| [Obi 制作手册，导出及验证章节](https://daisy.org/info-help/guidance-training/content-creation/description-of-various-functions-in-obi/) | 实际有声书制作软件导出 WAV、SMIL 和导航，并要求制作人员在导出后用校验器检查时序，可设置容差。 | 选择面向批处理的编译与校验两个入口，允许在另一台机器复核发行文件。采样帧作为裁切与校验单位。 |
| [Audacity Manual，Importing and Exporting Labels](https://manual.audacityteam.org/man/importing_and_exporting_labels.html) | 编辑人员可把录音标签导出为制表符分隔的文本。这提供了实际的章标数据来源。 | 源清单把章名与全书秒数关联，输出保留原始章标、对齐后的实际位置，方便与制作标签逐项核对。 |

独立对照还使用 FFprobe 的采样率与 `duration_ts` 核对附带音卷文件头。参照资料仅通过链接提供。软件、测试、叙述文字和输入清单均为本批原创。样音由 FFmpeg 的 Flite kal 语音朗读原创文字产生，生成器见 [make_recording.py](../demo/make_recording.py)。仓库内不分发第三方语音模型、工具软件、规范原文或他人的有声书。
