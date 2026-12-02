# 实施记录

| 阶段 | 实际变更和验证 | 后续问题 |
|---|---|---|
| V0 | 独立探查整 254 字节非零块。python3 evidence/v0.py 逐项验证裸 FF 块、补 01、补 01 01 三种输入，输出分别为 254、254、255 字节。[结果](../evidence/v0.txt) | 未覆盖多个分隔符和真实文件读取。 |
| V1 | 增加分块编码、限长接收、绝对区间、错误后恢复、stdin/多个文件编码及两种接收入口。python3 -m unittest -v 通过四组用例，检查 128 种分割的完整结果；python3 framejetty.py inspect examples/packets.cobs --chunk 2 返回 1，保存五条结果。[测试](../evidence/v1-tests.txt) · [回放](../evidence/v1-inspect.jsonl) | 待独立评审。 |
