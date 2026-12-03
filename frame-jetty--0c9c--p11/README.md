# Frame Jetty · 二进制帧回放台

串口记录的读取边界可能切进一条消息，也可能一次覆盖数条。Frame Jetty 逐帧检查零分隔的 COBS 记录，标出损坏区间，从下一条消息继续读。适合检查已保存的捕获文件，或接收上游转发的二进制管道。核心与命令行共用一套 Python 3.10+ 标准库实现。

```sh
python3 framejetty.py inspect examples/packets.cobs --chunk 2
python3 framejetty.py decode examples/clean.cobs | cmp - examples/payload.bin
python3 framejetty.py encode examples/payload.bin | python3 framejetty.py inspect
python3 -m unittest -v
```

第一条会得到五行 JSON，退出 1。第一帧解出 ff 0a，第二帧为空，第三帧偏移 6 处的长度码得不到足够数据。程序从偏移 9 解回 42 00 43。最后一次读取在偏移 16 遇到 EOF，尚缺分隔符。静态样本由独立的十六进制串构造，前两字节数据取自 PacketSerial 教程的发送示例，其余均为构造样本。

**命令行**。encode 将每个文件视作一条消息，省略文件或传入一次 `-` 可读 stdin。decode 将所有有效载荷直接写入 stdout，诊断逐行写入 stderr，适合将输出交给另一工具。空载荷占零个输出字节，查看消息边界请用 inspect。inspect 为每个有效和拒绝的区间输出一行。--chunk 控制单次读取大小（1 至 16,777,216 字节）；--max-body 限制每个编码体长度（不含分隔符），默认 1 MiB。退出 0 表示完整成功，1 表示存在拒收，2 表示用法或 I/O 错误。编码器将单个大文件视作单帧，接收大帧时需设定足够的限额。

**偏移**。start、end 为捕获文件的零基半开字节区间，含已读分隔符。short_block 的 offset 指向无法满足的长度码，empty_body 指向孤立分隔符，over_limit 指向第一字节越界，unterminated 指向 EOF。达到大小限制后只计数直至下一分隔符或 EOF，报告一次；越界优先于缺少结尾。空载荷编码为 01 00，孤立 00 拒收。COBS 只验证结构，合法编码中的数据位翻转需要上层校验判断。

**库入口**。encode_chunks(chunks) 接收一个 bytes 分块可迭代对象，产出含最后分隔符的非空 bytes。receive(chunks, max_body=1048576) 为每个区间产出不可变 Frame，其 payload 为 bytes 或 None。两者为惰性生成器。接收方暂存至多 max_body 个编码字节，加上当前调用方分块、解码工作区及调用方持有的结果。编码方暂存至多 254 个数据字节。以 254 个非零字节收尾时，编码省略空尾块，解码接受两种表示。

```python
from framejetty import encode_chunks, receive
wire = encode_chunks([b"left", b"\x00right"])
frame, = receive(wire)
assert frame.payload == b"left\x00right"
```

[需求与参照](docs/design.md) · [迭代与证据](docs/stages.md)

## 保留消息边界交接

对包含空消息或任意二进制的捕获，用 `decode --records` 将每个有效载荷写为“四字节大端无符号长度 + 原始载荷”。空消息写四个零，空归档是零字节。可以直接交给下一班或用 `encode --records` 恢复零分隔帧。重编码保留载荷与顺序，末尾满块统一使用本工具的紧凑表示。带错误捕获仍会写完后续有效记录并返回 1。

```sh
python3 framejetty.py decode --records examples/packets.cobs > recovered.records
cmp recovered.records examples/recovered.records
python3 framejetty.py encode --records recovered.records | cmp - examples/clean.cobs
python3 -B evidence/replay.py
```

长度归档没有重同步标记，长度不足、数据短缺或超限时程序报告出错记录的起始偏移并停止，先前完整记录已输出。默认每条归档载荷限 1 MiB，用 `encode --records --max-payload N` 调整。每条先完整读入才发布；库中的 `read_records(stream, max_payload=1048576)` 支持可能短读的阻塞二进制流。归档不含来源区间，保留 inspect 索引或 decode 的 stderr 可以回查原捕获。

[固定二进制交接样本](examples/recovered.records) · [独立向量及内存探查](evidence/v3-replay.txt) · [独立验收](reviews/acceptance.md)
