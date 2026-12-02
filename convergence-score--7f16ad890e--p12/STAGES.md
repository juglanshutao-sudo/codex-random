# 阶段记录

## V0 · 积分与反演

风险是把“时间上一半”误当作“主题拍数上一半”。先实现独立的分段线性正速度积分与反演器，覆盖匀速、渐快、渐慢与非单调形状。用 30000 个数值中点对反演位置独立重积分，并用闭式解核对线性渐快样本。4 个样本的重积分相位与 0.5 相差均小于 1e-8。渐快和渐慢的半程分别为 0.618033989 与 0.381966011。输入与重跑程序位于 [v0_probe.py](evidence/v0_probe.py)，原始读数保存在 [v0-output.json](evidence/v0-output.json)。命令为 `python evidence/v0_probe.py`。此时尚无整曲、MIDI 或实测端到端音符时刻。

## V1 · 从作曲参数到分轨演奏

在同一主题上实现独立进场、移调、动态、声像、分段速度形状以及多个会合点。输出标准 MIDI 后用文件解析器读取实际起落，生成试听、时间谱和校验摘要；每个乐句的锚点须能指认真实起音。保留完整演奏输入快照，可由新进程重开。

- 生成与复核：`python canon.py render examples/crossing.json new-take`，`python canon.py verify new-take`。交付 [demo/](demo/)，其中 MIDI 共 4 轨、60 个音，WAV 共 399040 个立体声帧。
- 替换第一个锚、重开重渲染、保护旧 take、错误输入、篡改检测：`python evidence/v1_workflow.py`。新进程渲染与原始四个文件摘要一致；A 移到 4.375 秒以后 B 仍为 8.2828125 秒，两个演奏文件都发生改变。见 [原始输出](evidence/v1-workflow.txt)。
- 用外部 Java Sound 解析器检验已写入磁盘的 MIDI：`java evidence/ReadMidi.java demo/performance.mid`。识别 PPQN=960、60 次起音和 12.25 秒结束点；A 与 B 的各三个起音分别位于 tick 7440 和 15903。见 [外部解码输出](evidence/java-midi.txt)。
- 听感没有独立被试评价。试听使用三种近似音色，声部内保持单音；长于两分钟的离线工程以及实时速度修改不在当前预算内。独立评审须基于冻结版本开展。
