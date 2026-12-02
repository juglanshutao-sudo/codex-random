# 实施记录

| 阶段 | 实际变更和验证 | 后续问题 |
|---|---|---|
| V0 | 独立探查整 254 字节非零块。python3 evidence/v0.py 逐项验证裸 FF 块、补 01、补 01 01 三种输入，输出分别为 254、254、255 字节。[结果](../evidence/v0.txt) | 未覆盖多个分隔符和真实文件读取。 |
| V1 | 增加分块编码、限长接收、绝对区间、错误后恢复、stdin/多个文件编码及两种接收入口。python3 -m unittest -v 通过四组用例，检查 128 种分割的完整结果；python3 framejetty.py inspect examples/packets.cobs --chunk 2 返回 1，保存五条结果。[测试](../evidence/v1-tests.txt) · [回放](../evidence/v1-inspect.jsonl) | 待独立评审。 |
| V2 | FJ-1：读取参数超过系统整数范围会抛出 OverflowError。新增 CLI 回归并先复现退出 1，随后在参数层把读取大小限定 1 字节至 16 MiB，非法值返回 2。用原命令复验，正常文件与管道继续读取。[失败重现](../evidence/v2-red.txt) · [错误响应](../evidence/v2-error.txt) · [五组测试](../evidence/v2-tests.txt) | decode 拼接载荷时丢失帧边界与空帧，现场交接需能保留边界。 |
| V3 | 为含空帧的交接增加 u32 大端长度归档及反向重放，逐条处理，保留边界。模拟一次只返回 1 字节的二进制流，修正以首个短读作为 EOF 的实现。python3 -m unittest -v 共 9 组通过；原始坏流恢复出的 17 字节归档与独立样本逐字节相同，重放得到原有干净捕获。python3 -B evidence/replay.py 对照 2,172 个整帧独立向量，并在 256 字节上限下排空 8 MiB 后解回 K。[测试](../evidence/v3-tests.txt) · [内存与向量](../evidence/v3-replay.txt) · [交接二进制](../examples/recovered.records) | 无校验和，截取后恰好合法的首帧与任意结构合法的数据损坏无法辨认。没有对接真实串口硬件。 |
