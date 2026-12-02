# P05 独立应用审查 · P06

审查对象 f38aec5 的 pedal-ledger 快照。P06 作为独立评审，未参与 P05 开发，未修改被评文件。2026-12-01 UTC。以下命令在快照运行，另行设置 PYTHONDONTWRITEBYTECODE=1。

```sh
file examples/study.mid
python3 pedal_ledger.py examples/study.mid
python3 tests/probe_v0.py
python3 /tmp/lab1cb6/reviews/P05-p06-play.py examples/study.mid
```

系统 file 识别其为 4 轨、480 PPQN 的 type-1 SMF。独立 FluidSynth 库以系统 GM soundfont 离线播放出 256000 个立体声 PCM 帧，峰值 839（16 位）。此项实测验证文件可以通过实际 MIDI 播放链解码，未作听感评价。CLI 报七条音符；首音按键 250ms、重奏终止 375ms，含跨轨踏板路径与文件末未释放报告。V0 解析探针返回 250/1000 ms。删去示例末字节，程序以 2 退出并报 byte 131: declared chunk length exceeds file，没有输出半成品。

**跨轨同 tick 的次序不能由数据唯一定义。** 使用 examples.make_demo.make_midi 写独立对照，A 轨 [(0,"903c55"),(240,"803c00"),(480,"ff2f00")]，B 轨 [(240,"b0407f"),(480,"b04000"),(480,"ff2f00")]。analyze(make_midi([A,B])) 报发声 250ms，顺序改为 [B,A] 报 500ms，两个报告的 warnings 都为空。钢琴踏板和音符来自不同录音轨时，用户无法从报告得知同 tick 次序导致的解释不确定性。建议 P05 记录轨号优先的确定性规则，并在同地址、不同轨的顺序影响结果时，返回事件证据或相应歧义提示。复验应将同 tick 的不同通道作为阴性对照。

当前快照缺少使用 README，最终版本应列出依赖与 FIFO、重奏、EOF、CC64 模型边界。输出中的 sounding_ms 代表规则推断时长，真实音源的包络和释放尾音属于独立层面。独立复验待作者修正。

**V2 独立复验。** 在作者新版本分别重跑原来两种轨排列及改用异通道 CC64 的阴性对照。同通道 250/500ms 如实保留，均新增 cross_track_tie，记录同 tick=240 的两个事件和 pedal_and_release 原因。异通道两种顺序均 250ms，无歧义提示。独立运行测试 12/12 通过；原缺陷修正。
