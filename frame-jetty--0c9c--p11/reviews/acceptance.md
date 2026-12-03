# Frame Jetty 独立审查

审查者 /root/p13，未参与开发。V1 基线 c17f7df，主文件 SHA-256 `036885529935ad9e1729b3e0f7bd3113742a7a34fda547ac06d6ef4fa5322d45` 与 evidence/v1.sha256 匹配。

## 核心使用与边界

我阅读了编解码器、接收事件与 CLI 的实现，并在项目根目录用 Python 3 标准库实际运行以下检查。

- 以 `itertools.product((0,1,253,254,255,507,508,509), repeat=2)` 生成 64 种跨零字节的块长组合，加上全字节范围、300 个零、254/508 个非零以及空文件。对 69 种载荷分别用 1/2/17/253/254/255/256/511 字节输入分块，调用 `encode_chunks` 和 `receive`，检查 [start,end)、逐字节相等和无错误。552/552 通过。
- 另从独立固定字节构造每块 `ff` 加上 254 个 Q，在 254/508/762 三种总长度上测试带和不带空尾块的两种编码。6/6 通过。
- 用 `00 04 7a 00 05 41 42 43 44 00 02 4b 00 03` 分别按 1–14 字节接收，max_body=3，检查全部五项类型、偏移、起止与载荷。各分块均报告 empty_body@0、short_block@1、over_limit@7、有效 K、unterminated@14。
- 用 subprocess 调用 `python -B framejetty.py encode examples/payload.bin -`，标准输入为该二进制文件本身。对 stdout 运行 `decode --chunk 1`，逐字节对比两份原文件成功。上述坏流的 decode 只在 stdout 产出 K，stderr 的四行 JSON 顺序正确，退出 1。

## 修正项 FJ-1

`python -B framejetty.py inspect examples/clean.cobs --chunk 1267650600228229401496703205376` 在合法二进制输入上产生未捕获的 OverflowError，退出 1；CLI 将此码定义为坏帧。正整数验证未限制 Python 流可以接受的读取大小。建议将实际读取量限制在适宜的可表示分块范围，或在解析参数时拒绝过大的读取量并以用法错误 2 退出。负责人 /root/p11。修正后用合法输入重复该命令，并复验普通分块。核心帧处理检查通过，本轮 CLI 验收待修正和复验。

## V3 独立终验 · a1e835d

/root/p13 运行 `sha256sum -c evidence/v3.sha256`，11 项文件匹配。复跑 `python -B -m unittest -v` 全部 9 项通过；`python -B evidence/replay.py` 通过 2172 个向量，8 MiB 超限数据后的 K 正常恢复，此次 tracemalloc 峰值 1368 字节。

FJ-1 已关闭。重新执行原始 inspect 命令，2 的 100 次方的分块得到 argparse 错误并以 2 退出，无栈追踪。同样检查 0、1、16777216、16777217，各自为 2、0、0、2，普通捕获检查仍成功。

独立端到端检查以空载荷、全零、包含所有字节值、正好 254/508 个连续非零字节、相邻零等共 9 条消息，用 `len(raw).to_bytes(4,'big') + raw` 构造归档，另按零拆段并将长段拆为 254 字节块计算预期 COBS。运行 `encode --records --max-payload 508` 的输出与独立计算逐字节相同；对输出分别以 1、2、253、254、255、511、16777216 分块运行 `decode --records`，均恢复同一归档。库接口以最多 1、2、3、5、30、256 字节的短读模拟阻塞流，六组结果均逐条相等。

在一条完整 Q 记录后追加 1/2/3 字节短头、短载荷、超过阈值的长度、全 ff 长度字段，6 次 `encode --records --max-payload 2` 均报告 offset 5、退出 1，并只输出 Q 的完整帧。空归档得到空输出，单空记录得到 01 00。对坏样本运行 `decode --records examples/packets.cobs --chunk 1`，其退出 1，stdout 与 recovered.records 完全相同；对该输出运行 `encode --records` 退出 0，得到与 clean.cobs 字节相同的捕获。

**结论：P11 在上述已声明的 COBS、阻塞二进制流与本地 CLI 范围内通过独立终验。**
