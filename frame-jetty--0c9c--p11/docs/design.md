# 使用情境与取舍

设备开发者把串口内容录成二进制文件后，希望在一次异常后追踪下一条有效报文。PacketSerial 的接收回调与溢出指示、postcard 的分块读取示例是这个需求的公开依据。项目未接入真实串口；examples 为可重复的文件及管道回放。

2026-12-02 实际查阅并用于设计的参照如下。

| 参照 | 读到的具体行为 | 本工具的设计与验证 |
|---|---|---|
| [PacketSerial 编码源文件](https://github.com/bakercp/PacketSerial/blob/master/src/Encoding/COBS.h) 和 [操作教程](https://github.com/bakercp/PacketSerial/blob/master/docs/GETTING_STARTED.md) | 每满 254 字节立即写块，循环结束仍补末块。教程使用 ff 0a 作示例，并检查接收溢出。 | 边界测试接受附加 01 的编码；把教程两字节按线上格式写入演示文件，记录字节区间供查错。 |
| [Python cobs 文档](https://pythonhosted.org/cobs/cobs.cobs.html) | 编码体不含零，未满足码长或体内包含零均应拒收，接口以单个字节串为单位。 | CLI 先识别线上分隔符，将短块拒收定位至长度码，从下一帧恢复。 |
| [Rust cobs::CobsDecoder](https://docs.rs/cobs/latest/cobs/struct.CobsDecoder.html) | feed 单字节、push 分块，以分隔符完成一帧，调用者提供输出缓冲区。 | 用每种分割方式核对相同的输出和绝对偏移，额外报告 EOF 未闭合区间。 |
| [postcard CobsAccumulator](https://docs.rs/postcard/latest/postcard/accumulator/struct.CobsAccumulator.html) | 串口分块可能同时含下一条消息的数据，示例在余下窗口继续喂入，还处理 OverFull。 | 保留同一块内分隔符后的消息，超过编码体上限时丢弃至下个分隔符。 |

独立实现，运行与测试均不需第三方依赖。本地只有同名的非 Go 命令，选择可直接验证的 Python 3.12 开发，最低版本 3.10。适用边界是普通零分隔 COBS，不解包 COBS/R、SLIP 或带协议级 CRC 的应用层载荷。
