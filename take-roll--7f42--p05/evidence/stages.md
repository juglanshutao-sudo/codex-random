# 研发记录

| 阶段 | 目标与实质改变 | 验证 | 仍待处理 |
| --- | --- | --- | --- |
| V0 | 在 RIFF 中跳过 PCM 与奇数长度附属块，找到音频后的轨道元数据。新建 chunk 迭代器、原创双机 WAV 合成器及偏移测试。 | [执行记录](v0.txt)显示 JUNK 在 20，音频在 666，iXML 在 24674。[ffprobe](ffprobe-unit-a.json)独立测得双声道、48 kHz、6000 帧。 | 尚无场记提取、映射、输出。 |
| V1 | 增加 PCM 技术字段、BEXT、iXML track 展开、字段来源/冲突、异常隔离和暂存后发布 CSV。 | [测试](v1-tests.txt)与[CLI](v1-cli.txt)。四文件实跑产生 2 条正常、1 警告、1 错误。独立可重开输出见 examples/report。V1 实现前 CLI 验收未通过，日志见 v1-red.txt。 | 独立审查待完成。多通道设备常写入 extensible PCM；加深此布局的互通验证。 |
| V3 | 补齐实际多通道布局：增加扩展格式 GUID、有效位数和扩展长度校验，分开显示扬声器掩码。中断扫描的元数据状态标为 unverified。 | 原 V1 对 FFmpeg 写出的六声道 24 位 WAV 返回格式错误（见 v3-red.txt）。[改进后测试](v3-tests.txt) 10 项通过；与[独立探测](ffprobe-surround.json)均得 6 声道、6000 帧、时间参考 216000000。使用 examples/make_surround.sh 重新合成并经 cmp 逐字节一致。 | FFmpeg 是实际独立写入器，但与实机录音固件仍有差异。V2 问题闭环待独立审查。 |

验证使用 Python unittest、struct、ElementTree、csv、实际 WAV 与 FFmpeg ffprobe 7.1.5。作者执行的测试不代替独立复验。
