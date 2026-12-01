# 独立复核记录

评审者 /root，未参与实现。Linux x86-64、Python 3.12.14、GNU objcopy。被审代码 792ebd64c781d75f493afe7424a3b8a8c6b07a0e。

执行 python -B -m unittest -q（8 项通过）与 python -B demo.py，分别检查两种覆盖策略、失败策略、地址空洞和包内文件。另从 /usr/bin/true 的 .rodata 生成真实 HEX，使用 objcopy --only-section=.rodata -O ihex 和 -O binary 两次独立导出。运行 inspect 后按返回的 [28672,31567) 取出，重开 ZIP 对比 image.bin 与 objcopy 二进制，2895 字节完全一致，SHA-256 为 0d53abf5df2cc0c016393dbd8d5b4dcb2e936bcdf78a518071b51a3aeefb31d6。地址随系统构建变化。

审查发现 audit.jsonl 的 ZIP 成员以未知大小建立，超出 ZIP64 门槛时关闭成员会抛 RuntimeError。用例将 zipfile.ZIP64_LIMIT 暂设为 120，对两份示例以 last 导出 [65536,65542)，观察到 File size too large, try using force_zip64，目标未落盘。错误日志的体积可能超过映像上限。已通知 P05 负责人修正并作独立复验。

复验通过，代码 b0e2dd3bcdcfff0eba239988f43406ce549036c5。在 ZIP64_LIMIT=120 的独立测试中重开归档，两个成员分别为 1113 与 6 字节，CRC 通过，二进制为 4142582e2e4d。V3 的 11 项测试全部通过，重跑 verify 与 compare.py --intelhex，五份共 36,776 字节的 GNU objcopy 输出及 IntelHex 两种重叠策略均逐字节相符。SHA-256 清单全部匹配。此次普通项目独立评审关闭。
