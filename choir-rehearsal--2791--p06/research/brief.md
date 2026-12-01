# P06 · Choir Split / 合唱声部分轨练习包

## 具体需求

指挥收到的是两行四声部的合唱谱。女低音团员需要听自己的进音、按小节找排练位置。仅按谱表分轨会让女高与女低一起发声；按全曲的 voice 编号分轨又会把不同谱表上的同号声部混在一起。Islington Choral Society 在成员指南中推荐过单声部练习音轨。这证实了使用场景；从团体自有 MusicXML 离线生成 MIDI 是本项目提出的解决方案。[合唱团成员指南](https://www.islingtonchoralsociety.co.uk/members)

## 三个一手参照与取舍

1. CyberBass 将合唱练习资料按声部分发，提供段落循环和调速。借鉴独立领取练习材料的流程，使用团体自己提供的谱与本地生成的标准 MIDI 文件。[CyberBass 官方播放器手册](https://www.cyberbass.org/Content/PlayerUsersGuide.pdf)
2. MuseScore Studio 的手册用两行四声部明确说明两个谱表可各自使用 voice 1、2。发现与选择以 part、staff、voice 三元组为准，输出文件保留标识；同声部写成柱式和弦就整体保留，分配唱名由指挥决定。[MuseScore 多声部手册](https://handbook.musescore.org/basics/working-with-multiple-voices)
3. W3C MusicXML 4.0 教程给出音长单位、休止、跨音符连音线、和弦以及游标移动实例。将这些规则转换成可回听与可解码检查的时间轴。[W3C MusicXML MIDI 教程](https://www.w3.org/2021/06/musicxml40/tutorial/midi-compatible-part/)

## 交付范围

Python 标准库本地 CLI。输入普通 score-partwise MusicXML。inspect 输出曲名、声部标识、谱表和音符数；export 生成所有声部或所选声部的单轨 MIDI 和 timeline.csv。CSV 按小节记录源小节号、绝对四分拍、起始秒数和排练记号；MIDI 共享全谱速度与总长，保留前后休止。原创短谱、两条实用命令和示例预期随源文件提供。识别反复或跳转时提示需先展开谱；范围限定为按书写次序演奏的有音高合唱谱。

## 实现难点与验收

- 逐小节解码 backup/forward、音符及休止，按经过的最大位置确定小节长度。用分数存四分拍，并以所有声部的共同小节边界对齐；弱起按实际长度，普通小节兼顾拍号。样例让第二声部在 backup 后先休止一拍。
- chord 使用前一主音的起点，保留各自时长；跨小节 tie 按声部、音高和时间连续性合并。给出和弦、尾休止、跨小节延音与下次同音再发声的二进制事件断言。
- 把 sound tempo 与排练记号定位在全谱时间，按分段速度积分秒数，MIDI 写 tempo meta、音符开关与曲终。使用独立 SMF 解码器核对绝对 tick、速度和所有轨道的曲终。
- 对无效 XML、timewise、无法定位的声部和未展开的跳转返回有意义的错误；明确输入边界。用临时目录跑完整命令、检查输出清单与 CSV，在不覆盖现有输出的条件下重复执行。

资料查阅日为 2026-12-01 UTC。目标质量是不同声部导出的 MIDI 能按小节与总谱对齐。此任务采用本地 CLI，不依赖乐谱编辑器；浏览器播放器会引入设备和合成差异，暂不采用。验收以写入磁盘的 MIDI 字节和 CSV 为准。

## 实施顺序

1. 在 research/cursor_probe.py 探查同一小节按文档顺序累计时值产生的误差；与手算声部对照。
2. 在 tests 内先编写独立 MIDI 解码及端到端断言，以原创 examples/rehearsal.musicxml 检查多谱表与两种速度。
3. choir.py 负责解析、声部发现、CLI 和时间线；smf.py 负责精确换算和 MIDI 编码。
4. 留存可直接播放的实际输出、验收命令与原始文本结果，送独立评审。
