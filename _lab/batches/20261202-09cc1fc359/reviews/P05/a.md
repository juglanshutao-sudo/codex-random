# P05 · 独立操作与导出评审

独立评审甲 /root/review_a，未参与项目实现。评审对象为 create_batch 20261202-09cc1fc359 的 V1 提交 `f491df993a66eefaccb07e18b9bcd5dd1abbe24e`。从该提交逐个导出 Git 对象，在 Linux x86_64、Python 3.12.14 下运行。

从协作方的样本获得轨 2、通道 10 的 24/26/42/44 四个打击键，换用同一份 CSV 在相邻、重叠、重击三段上逐一调用 CLI。相邻允许输出，tick 92 与 120 的合流分别被拦截；给重叠谱换为 separate.csv 后输出成功。Java Sound 另进程复读源和两份新文件，每份 75 事件、50 个待映射消息，相邻样本和恢复样本实际分别有 20 和 18 处键号改变，其余逐事件一致。10 项既有测试也全部通过。完整运行记录在 a-demo.txt。未连接物理鼓机。

**A05，可复现的逐音压力错位。** 新建 SMF0、PPQN 96，在通道 10 的源键 24 上依次发送 note-on、polyphonic key pressure、note-off，后两事件的 delta 均为 5。24→36 的公开映射得到退出 0 与 ready，重新读出三个键号为 36、24、36。MIDI 1.0 的 0xA0 通道消息明确携带键号，若目标设备用它处理镲片截音或逐音压力，压力会投向另一键。保持“只改 On/Off”的既定保证时，应显式指出并阻断受影响的改键压力，或引入可选的逐音压力映射；不相关通道和恒等映射要能正常导出。复现输入、输出和实际报告见 a-pressure.mid、a-pressure-v1.mid、a-pressure-v1.json。[MIDI 1.0 通道消息](https://midi.org/summary-of-midi-1-0-messages)

命令为 `python -B drum_map.py convert a-pressure.mid --track 1 --channel 10 --map samples/separate.csv --output pressure-out.mid`，将评审输入放到项目目录或改成其绝对路径。原样 MIDI 保留速度、事件排布和运行状态的策略可继续使用。项目已明确适用设备边界，但这一合法 SMF 事件现可在无提示情况下失去原有表现，应补回归与恢复说明后复审。
