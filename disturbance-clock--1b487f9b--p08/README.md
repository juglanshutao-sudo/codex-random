# 录波分段时标簿

档案维护人收到一对 COMTRADE 1999 CFG/ASCII DAT，可逐行复核采样表与 DAT 时戳是否一致，找出换段处第一个超差的样点，保留原始行号、时间戳整数与触发前后的位置。适用于单一离线档案的交换验收。输入文件只读，结果写到标准输出。示例均为原创合成数据。

## 运行与复现

在此目录以 Python 3.9+ 运行，仅用标准库。

```sh
python3 clock.py examples/switch.cfg
python3 clock.py examples/switch.cfg --format json
python3 clock.py examples/switch.cfg --dat examples/disorder.dat --format csv
python3 clock.py examples/free.cfg
python3 -m unittest discover -s tests -v
python3 stages/v0.py
```

命令自动找同目录同 stem 的 DAT，接受大写扩展名。用 `--encoding cp1252` 等指定 CFG 和 DAT 的文本编码。JSON 含整份报告、段表、边界、缺号区间、首个超限见证及所有行；CSV 只存逐行证据。JSON/CSV 的微秒字段是精确的整数字符串或分数字符串（如 `127/2`）。输入错误退出码为 2，可解析且已出报告为 0，即使有超差。可用 `> report.json` 等重定向到新文件。

## 如何读一次核查

示例从 #1 记时，#4 仍属于 1000 Hz，#5 开始 500 Hz。先累积三个 1000 µs 间隔，再为 #5 增加 2000 µs，推定为 5000 µs。DAT 的 2503 乘以 TIMEMULT 2 得 5006 µs，残差为记录减推定的 +6 µs。触发晚于首样 4000 µs，所以此点的两种距触发时刻是 +1000 和 +1006 µs。默认对最近整数 tick 量化取半 tick 容差，绝对残差严格大于容差才记超限。对截断写出的设备可依据设备文件说明调整，如 `--tolerance-us 2`。首处按 DAT 行序选取。[人读示例](evidence/demo.txt) · [机器报告](evidence/demo.json)

跳号工作例中缺号全集为 #3、#6–7。行序正向跳跃记 `forward_jump`，后来补到的样点从全局缺号中扣除。倒序和复现分别记 `sample_reversal`、`duplicate_sample`，本行可有多个标记。数值时戳低于上一可用时戳记 `timestamp_reversal`。超过 CFG 最后一个 endsamp 标记 `outside_cfg` 且无推定值。程序为缺号保留区间，未插入人造样点。若只读到前一半的行，报告仍显示缺尾。

## 时钟含义和适用范围

- 按原始样号定位所属第一段满足 endsamp ≥ 样号的段。#1 时刻为零，每个后继样点增加该样点所在段的周期。采样率、倍率和残差运算用有理数。起始与触发日期按日/月/年，可跨日，保留微秒，无时区转换。
- DAT 整数 tick 乘 TIMEMULT 后为文件记录的相对微秒，不能直接证明外部实时时钟准确。每行保存原 tick。空字段为 `blank`；有多个样号记录零、且全文件无非零 tick 时，将零值标为 `ambiguous_zero_column`，不用于误差判断。正常变化序列中的首点零为可用记录。单个零观测没有足够上下文去确认设备是否占位。
- 未知采样率支持 `nrates=0` 后跟 `0,末样号`，亦接受唯一 0 Hz 段。此时只由可用 DAT 得到记录时间；表中 `·`、JSON null、CSV 空字段表示该量无法计算。每个字段均未知的行仍然保留。
- 范围为 1999 两文件、UTF-8 或指定编码、完整通道表、整型非负 DAT tick、正倍率和单调递增的段末样号。DAT 的通道列核对数量；模拟值、数字值和 CFG 通道特性不参与核查。TIMEMULT 必须显式给出。不解析二进制、CFF、其它版本、通道偏移、时间同步质量及跨设备对时。样点保存于内存，主要开销随实际 DAT 行数增长。结论仅描述文件的行时钟。
- 软件定位点与量化模型有已知不确定性。CSV 中的通道标签可包含非 ASCII 文本；若设备使用其它日期顺序、毫秒以外的厂商私有刻度或绝对时区约定，应先取得导出说明。没有现场数据或访谈证明节省了多少工时。

## 参照与验收

1. python-comtrade 在相同输入上读取通道、处理多版本和二进制，已覆盖多速率样点累积。此工具并列保留可用 DAT 和 CFG 时刻。实读上游源码 `_get_time`、分段准备及 `TestTimeWindowLoading.test_read_window`，对提交 cf9ae797f47cce994c2930b3f7bc93849e3d088a 运行七点推定交叉验证。可选复现为 `python3 tests/compare_reference.py /path/to/python-comtrade`，常规验收不需外部仓库。[上游](https://github.com/dparrini/python-comtrade) · [多段修复](https://github.com/dparrini/python-comtrade/pull/53) · [本次实测](evidence/oracle-v1.txt)
2. GSF COMTRADE Parser 为独立 .NET 实现。实读其 ASCII 路径，设置 InferTimeFromSampleRates 时优先按 rate 推算，否则由时间字段乘 TimeFactor，另有时区恢复。此工具保留不带时区的起始、触发和相对差值，无 .NET 协议栈或上位机集成。[GSF Parser](https://github.com/GridProtectionAlliance/gsf/blob/master/Source/Libraries/GSF.COMTRADE/Parser.cs)
3. OMICRON TransView 可查看故障录波的模拟和二进制量及曲线。用户现有浏览器可配合本工具的逐行时间证据；这里没有实现波形查看和多信号交互测量。该项根据批内研究者查阅的产品页，负责人访问时产品站返回 HTTP 403，未操作商业软件。[TransView 产品](https://www.omicronenergy.com/en/products/transview/) · [SEL 应用背景](https://selinc.com/api/download/104557/?lang=en)

先验、反例与结果见 [证伪标准](stages/00-protocol.md)、[原型输出](evidence/v0.txt)、[测试记录](evidence/tests-v1.txt) 和 [版本记录](stages/history.md)。

## 换段现场记录

每个换段同时列出旧段的最后样号、新段的最初样号及各自所有 DAT 见证行。行号保持原顺序，重复样本逐一保留，空戳标出原因，缺号的一侧显示“缺号”。从报告可直接区分推定换段时间与记录仪实际留下的数值。JSON 的 `last_observations` 与 `next_observations` 提供相同明细。[含乱序与重复的报告](evidence/boundary-witnesses.txt) · [末尾 SUB 的处理](stages/V2.md) · [十项回归](evidence/tests-v3.txt)
