# 研发记录

| 阶段 | 目标与实质改变 | 验证 | 仍待处理 |
| --- | --- | --- | --- |
| V0 | 在 RIFF 中跳过 PCM 与奇数长度附属块，找到音频后的轨道元数据。新建 chunk 迭代器、原创双机 WAV 合成器及偏移测试。 | [执行记录](v0.txt)显示 JUNK 在 20，音频在 666，iXML 在 24674。[ffprobe](ffprobe-unit-a.json)独立测得双声道、48 kHz、6000 帧。 | 尚无场记提取、映射、输出。 |
| V1 | 增加 PCM 技术字段、BEXT、iXML track 展开、字段来源/冲突、异常隔离和暂存后发布 CSV。 | [测试](v1-tests.txt)与[CLI](v1-cli.txt)。四文件实跑产生 2 条正常、1 警告、1 错误。独立可重开输出见 examples/report。V1 实现前 CLI 验收未通过，日志见 v1-red.txt。 | 独立审查待完成。多通道设备常写入 extensible PCM；加深此布局的互通验证。 |

验证使用 Python unittest、struct、ElementTree、csv、实际 WAV 与 FFmpeg ffprobe 7.1.5。作者执行的测试不代替独立复验。
