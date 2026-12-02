# P07 Ogg Stitch 修复后独立复验

签署人：独立审查代理 /root/review_tools，2026-12-01 UTC。复验 git archive 冻结的 V3 `d8cabc48761fb01a08365e666ea8f3fed94f45bc`，前序修复 V2 `0b9a666`。

**P1 已关闭。** 重用第一轮保留的六页、434 字节故障文件，执行 `ogg_stitch.py inspect damaged-interleave.ogg --json -o recovered.json` 及 `extract damaged-interleave.ogg 0/17/1 -o A262.bin`。重开报告仍有 crc_mismatch 及 B 的 sequence_gap 两项。A 包导出成功，262 字节与 X×255 接 Y×7 逐字节相等，SHA-256 与之前的 libogg 独立结果一致，为 5fc0a1d761e8e7db0378900b131cf6320523eda8f40050a5784445e9e56f78fe。另从完整样本实删 A1 页，剩余 A2 的续包被拒绝，extract 返回 2，预存输出的 sentinel 字节保留。

**新增重分页比对。** 独立重写完整容器，把原 A 的跨页包压入一页、B 的两个数据包并页，交换数据页先后，并把 serial 17/34 改为 170/340。运行 `python3 compare_packets.py control-interleave.ogg repaged.ogg` 返回 0。重开结果显示 equal 为 true，两侧均为 2 流、5 包。再替换 A 包最后一字节并重新计算页 CRC，返回 1，准确报告 stream 0、包 1、serial 17/170、两侧长度均为 262，摘要不同。使用上述坏 CRC 文件作右输入则返回 2，标明 byte 341。项目 tests/verify.py 的 10 项测试通过。对该工具声明的包字节比较及归档恢复范围，复验通过。
