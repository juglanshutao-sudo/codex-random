# 阶段与实跑结果

## V0 · 验证目标键上的释放歧义

此前无实现。先做最小的 42/44 合键事件模拟，区分「先放后击」「先击后放」「真正重叠」。运行 `python3 -B checks/v0.py`，得到无冲突、tick 120、tick 100 三种结果。见 [原始输出](v0.txt)。V0 只处理内存中的四条事件，尚待实际 MIDI、保持字节和设备音色核对。

## V1 · 从文件选择到新文件、冲突定位和恢复

在 V0 之外加入 SMF 0/1 事件解析、保留原字节的键号修补、源键配对与目标占用审计、跨轨与端口检查、拍位计算、CSV 校验、全曲导入导出和防覆盖。轨 1 是旋律与拍号/速度，轨 2 是自写鼓谱，包含 25 次鼓击。所有事件由 [可再生的创作脚本](../samples/make_samples.py) 生成。

|实际命令|结果|
|---|---|
|`python3 -B checks/test.py`|10 项自测通过，含格式 0/1、边界顺序、跨轨、端口、错误配对、缺项、CSV、错误恢复、字节保持和输出防覆盖。|
|`SDL_AUDIODRIVER=dummy python3 -B checks/demo.py evidence/demo --java --audio`|正例合键、重叠阻止、同 tick 反序阻止、选择独立鼓件后成功。Java Sound 对两份输出各重读 75 事件，包含 50 条所选鼓击消息；正例改 20 个键号字节，恢复例改 18 个。|
|同一演示的音频阶段|从成功恢复的 SMF 以 FluidSynth、TimGM6mb 实际渲染，通过 FFmpeg 解码为 25,600 个 8 kHz 单声道样点，峰值 2,490/32,768。FFplay 使用虚拟音频设备播放到末尾。|

[四条转换及 Java/听音管线记录](demo/transcript.txt) · [先击后放反例](demo/retrigger.json) · [单元测试](tests.txt)。

V1 当时交批次负责人组织独立评审。硬件踏板导入、厂商音色包与真人听音均未验证。设备的 choke 规则仍由用户用目标音源确认。

## V2 · 修复 A05 逐音压力反例

独立评审甲在冻结的 V1 上给出 38 字节 SMF 0。轨 1、通道 10 的键 24 在 tick 0 击打、tick 5 接受逐音压力 69、tick 10 释放。用相同反例与 CSV 重跑 V1，三次事件的数据键号为 36、24、36。回归测试在修复前报出两处失败。[原始输入](../samples/pressure.mid) · [V1 实际输出](pressure/v1.mid) · [修复前测试](pressure/red-tests.txt)。

选中声部的 0xA0 至 0xAF 逐音压力现在使用与击打相同的映射，含运行状态压缩的事件。输出键号为 36、36、36，压力值 69 原样保留。跟踪可能经过合流作用到其他鼓件的压力，也报告跨轨声部搬移后留在原键的压力。测试覆盖恒等映射、与选轨无关的通道压力与逐音压力、只有压力的键和跨轨影响。[V2 输出](pressure/v2.mid) · [V2 计数](pressure/v2.json)。

Java Sound 采用独立实现，使用 A05 原始 SMF 和键号表验证旧输出，在轨内第二个事件拒绝旧输出。对新输出逐事件通过，再对含其他轨、其他通道和运行状态压力消息的 80 事件双轨乐句逐事件通过。完整命令随 V3 复现实验保存。[独立解码器记录](session/transcript.txt)

## V3 · 为实际乐句制备和复用映射

V1 参照 Midi File Mapper 的映射导入工作流，能读手写 CSV，编曲者需从 `inspect` 清单逐键抄入音色名和目标键。Cubase Drum Map 列出输入与输出音位。V3 直接从选中声部的实际键位生成兼容 CSV，按两套可编辑的音色表或以往确认的决定预填。名称缺失、重名和旧表陈旧时保留候选与未决行，未确认的表在导出前给出行号和源键。

`SDL_AUDIODRIVER=dummy python3 -B checks/session_demo.py evidence/session --audio` 实跑从两套设备表开始。第一首有 4 个源键，3 个唯一同名，1 个需要指定。留空时导出退出 1，未产生 MIDI。补上 Tight Foot → GM 44 后导出 25 对鼓击和 2 条逐音压力。对第二首重用同一份确认表，4 项全部沿用。Java Sound 核对两首曲的 80、75 个事件。首曲有 52 条选中键控消息，其中 20 个键字节变化，未选压力也逐一核对。渲染为 44.1 kHz 立体声 Ogg Vorbis 3.2 秒，FFmpeg 解出 282,240 个左右声道样点，峰值 -21.0 dB，FFplay 在虚拟音频设备播放到结尾。

首曲前后映射可逐行比较。[原始草稿](session/draft.csv) · [人工确认后的表](session/confirmed.csv) · [另一首的复用决策](session/reused-decisions.json) · [导出 MIDI](session/session.mid) · [GM 音频](session/session.ogg)。运行 `python3 -B -m unittest discover -s checks -p 'test*.py' -v` 得到 15 项通过，含名称归一化、歧义、陈旧映射、CSV 引号、复用与防覆盖。[测试实录](final-tests.txt)

V2/V3 已交批次负责人组织独立复验。当前尚无硬件踏板导入和不同设备压力响应的测量。
