# 阶段记录

## V0 · 积分与反演

风险是把“时间上一半”误当作“主题拍数上一半”。先实现独立的分段线性正速度积分与反演器，覆盖匀速、渐快、渐慢与非单调形状。用 30000 个数值中点对反演位置独立重积分，并用闭式解核对线性渐快样本。4 个样本的重积分相位与 0.5 相差均小于 1e-8。渐快和渐慢的半程分别为 0.618033989 与 0.381966011。输入与重跑程序位于 [v0_probe.py](evidence/v0_probe.py)，原始读数保存在 [v0-output.json](evidence/v0-output.json)。命令为 `python evidence/v0_probe.py`。此时尚无整曲、MIDI 或实测端到端音符时刻。

## V1 · 从作曲参数到分轨演奏

在同一主题上实现独立进场、移调、动态、声像、分段速度形状以及多个会合点。输出标准 MIDI 后用文件解析器读取实际起落，生成试听、时间谱和校验摘要；每个乐句的锚点须能指认真实起音。保留完整演奏输入快照，可由新进程重开。

- 生成与复核：`python canon.py render examples/crossing.json new-take`，`python canon.py verify new-take`。交付 [demo/](demo/)，其中 MIDI 共 4 轨、60 个音，WAV 共 399040 个立体声帧。
- 替换第一个锚、重开重渲染、保护旧 take、错误输入、篡改检测：`python evidence/v1_workflow.py`。新进程渲染与原始四个文件摘要一致；A 移到 4.375 秒以后 B 仍为 8.2828125 秒，两个演奏文件都发生改变。见 [原始输出](evidence/v1-workflow.txt)。
- 用外部 Java Sound 解析器检验已写入磁盘的 MIDI：`java evidence/ReadMidi.java demo/performance.mid`。识别 PPQN=960、60 次起音和 12.25 秒结束点；A 与 B 的各三个起音分别位于 tick 7440 和 15903。见 [外部解码输出](evidence/java-midi.txt)。
- 听感没有独立被试评价。试听使用三种近似音色，声部内保持单音；长于两分钟的离线工程以及实时速度修改不在当前预算内。独立评审须基于冻结版本开展。

## V2 · 修复相邻高拍号在时间谱中重叠

V1 独立审查报告指出，两个拍号 1000.001 和 1000.002 在 TSV 都显示成了 1000，连起落拍也出现假零时值。按报告给的原始输入先运行失败回归，再修改 `canon.py` 的拍号格式化。紧凑写法能无损回读时沿用旧格式，其余数值使用支持往返解析的表示。原演示的 MIDI、WAV、TSV 和校验摘要全部可重开。

复验命令为 `python -B evidence/v2_precision.py`。用单独的连续进程生成、验证演奏后，把 3 个声部共 9 个音的 18 个拍数分别回读为数字，与源主题的起拍和计算收拍逐个比较。修复后两个音的起落分别显示为 1000.001–1000.0015999999999 和 1000.002–1000.0028，MIDI 起落仍为 7680–8832、9600–11136 tick。浮点运算在部分收拍拍号留下较长尾数，表中保留实际数值。[失败记录](evidence/v2-before.txt) · [修复后输出](evidence/v2-after.txt) · [回归源码](evidence/v2_precision.py)

同时通过 `python -B canon.py verify demo` 和 `python -B evidence/v1_workflow.py`。已有 V1 take 若在谱表中丢失过精度，可从其中的 `score.json` 渲染到新的 take 目录，原始音高和曲线均在快照里。
