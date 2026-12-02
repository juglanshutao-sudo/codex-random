# Interval Choir · 排练交集

排练组织者收到团员用各自当地时间填写的空档后，可以用这个离线 CLI 找出同一批人能从头排到尾的最长候选区间。也可以查看允许中途换人的覆盖时段，安排轮换值班。纽约秋季示例中，两人值班可以连续 150 分钟，能让同一对团员一起排练的两个窗口各有 75 分钟。

## 第一次排练

在本目录使用 Python 3.9+ 和 IANA 时区数据库。Linux 通常自带系统 tzdata；缺少该库的平台可执行 `python -m pip install tzdata`。本次实际验证使用 Linux、Python 3.12.14、系统 tzdata 2026c。日常运行完全离线。

```sh
python choir.py examples/fall.json
python choir.py examples/spring.json --format json -o spring-report.json
python -m json.tool spring-report.json
python -m unittest -v
```

[完整秋季时段表](examples/fall.txt) · [可读回的 JSON 报表](examples/fall.report.json) · [输入](examples/fall.json)

将输入复制成自己的 JSON。每行记录包含同一团员的可用起点、终点和该行两个钟面时间所在的 IANA 区域。姓名是身份键，大小写敏感；同名成员请用不同标识。每个团员可以提交多条记录。跨午夜的终点写次日日期。

```json
{
  "quorum": 1, "min_minutes": 30, "display_zone": "Asia/Shanghai",
  "availability": [
    {"person":"Lin","zone":"Europe/Paris","start":"2026-12-06T23:45","end":"2026-12-07T00:30"}
  ]
}
```

- `quorum` 是每个候选区间所需的最少在场人数。`min_minutes` 按实际经过时间计算，恰好达标就入选。两个参数均为正整数。
- 输入精确到分钟。回拨时重复的当地时间必须显式指定 `start_fold` 或 `end_fold`，0 是第一次，1 是第二次。跳过的钟面时间会给出记录位置并要求改正。试运行 `python choir.py examples/gap.json`，应在 stderr 看到纽约 02:15 不存在，退出码 2。
- `display_zone` 控制全部输出的显示时区。各端点同时携带 UTC 偏移；秋天两个相同钟面读数可能相差一小时。`seconds` 是真实时长。
- 输出依次给出固定成员可连续参加的极大窗口、人数持续达标的极大窗口，以及每一相邻事件之间的名单和人数。极大表示无法向任意一端延伸并继续满足该类条件。固定成员窗口列出能完整参加的人；不同窗口可能重叠。若需整团到齐，将阈值设置为成员总数。
- 报表覆盖最早至最晚输入端点，包括中间的无人空档。空输入和无法满足人数的查询都是有效结果。默认写标准输出，`-o` 可替换已有报表；验证失败会保留原文件。JSON 报表可存档并由后续程序读取。

## 如何核对

先在 UTC 内按成员取区间并集，合并重叠与首尾相接的段。区间为左闭右开。同一时刻先移除结束的人，再加入开始的人，每人只计一次。扫描时将人数连续达标的相邻段接起，最后筛时长。固定名单计算只需考察有人加入的时刻，因为在两次加入之间可把起点向左延伸到上一个事件边界。将当时在场者按离开时刻从晚到早排，第 q 位的离开时刻就是该起点能达到的最晚终点。去掉被更早窗口包含的候选；保留能陪到终点的完整名单。

[测试](test_choir.py) 使用独立的逐分钟枚举器，生成 300 个有重叠、空档、过大阈值与随机起止点的小排班，穷举所有候选的全程成员交集，核对极大窗口、阈值覆盖和逐段出勤。另有纽约跳时/回拨、豪勋爵岛半小时回拨、等于门槛、重复 JSON 键及实际导出读回测试。合成示例不含个人日历数据。

## 立项和参照

本项目为批次 20261201-33f78d6c 的 P12，由 /root/p12 负责本目录。与批内其他工具的区别是按身份合并多条跨时区记录，直接求可轮换和固定成员两种连续窗口。难点是把歧义钟面值映射到绝对时间，并避免把可轮换的覆盖报成同组排练。V0 的失败条件是任一回拨、跳时、非整点时区没有得到预期 UTC 候选。[V0 实验与结果](v0/result.txt)

2026-12-01 查阅以下原始材料。前两项提供时间语义，第三项提供真实排期流程。由“一次投票要看具体成员能否出席”推断出计算全程固定名单的价值；工具只用公开工作流和合成输入验证，尚无真实合唱团试用反馈。

|实际查看的资料|借鉴与当前差距|
|---|---|
|[RFC 5545 §§3.6.1、3.6.4](https://www.rfc-editor.org/rfc/rfc5545#section-3.6.1)，规范原文|日历事件终点不含在内，free/busy 使用带边界的时间段。工具沿用半开区间，输入为明确提交的可用段。输出支持选中窗口的 VEVENT，输入暂不解析 ICS、重复规则或忙碌日历。|
|[PEP 495](https://peps.python.org/pep-0495/)，fold、gap 和 fromutc 部分|按两次往返转换检查 0、1、2 个实际瞬间，能处理半小时回拨。时区历史和未来规则随安装的 tzdata 变化。|
|[Doodle 参加团体投票](https://help.doodle.com/en/articles/9457279-how-do-i-participate-in-a-group-poll) 及[确定最终时段](https://help.doodle.com/en/articles/9457342-how-do-i-select-the-final-option-for-my-group-poll)，产品工作流说明|直接观察到参加者按时段投票、组织者选择并通知成员。这里从自由起止的空档推算候选，打印名单以便组织者选择。投票邀请、偏好等级和发送通知属于 Doodle 的工作流，目前由组织者自行处理。|

V1 的验收要求包括输入至导出的完整流程、正确区分轮班与固定成员、明确的 DST 错误与报表读回。更高目标是改善大排班的运行成本及组织者采纳候选后的交接。参见[迭代记录](ITERATIONS.md)。工具使用 Python 标准库 datetime、zoneinfo、argparse、unittest，作者通过命令行实际运行；代码和合成示例的许可见 [MIT](LICENSE)，参考资料保留各自原许可。

## 选定一个窗口，导入日历

从同一版输入生成候选清单，用清单左侧的编号导出所选窗口。编号按各类窗口的起始顺序排列；编辑输入后应重新查看编号。

```sh
python choir.py examples/fall.json --windows-only
python choir.py examples/fall.json --calendar fixed:2 -o rehearsal.ics
python choir.py examples/fall.json --calendar relay:1 -o shifts.ics
```

`fixed:2` 生成一场 75 分钟排练，说明栏列出能全程参加的 Ana 与 Chen。`relay:1` 会为整个 150 分钟安排交班。每一班恰有两人；成员仍能留下就继续当班。有空缺时优先让能够持续出席最久的人补位，离开时间相同则按姓名 Unicode 顺序取人。示例中 Ana/Bea 排 75 分钟、Ana/Chen 接 60 分钟、Chen/Dee 接 15 分钟。最低时长约束用于整个候选，最后一班可以更短。此规则旨在减少交接，未优化个人负担均衡。

在支持 iCalendar 的日历中选择“导入”并打开生成的文件。日历根据 UTC 起止时间换算成本地区域；活动说明列出当班成员。组织者可在导入后补充地点并联系团员。导出是一次性日历文件，同一内容再次导出会保留事件 UID。更改窗口或人员后请核对旧活动。随附[固定组日历](examples/fixed.ics)、[三班轮替日历](examples/relay.ics)和[第三方 icalendar 6.3.2 读回结果](evidence/ics-readback.txt)。已检查 UTC 时间、名单、UTF-8 多字节折行和特殊字符；尚未在桌面日历客户端手动试导。

## 六周排班的输出规模

```sh
python -B measure.py --emit-schedule six-weeks.json
python choir.py six-weeks.json --format json --windows-only -o candidates.json
python choir.py six-weeks.json --calendar fixed:1 -o first-rehearsal.ics
```

压力样本为合成的 96 名团员、4 个地区、42 天、4,429 条通知，其中含重复覆盖、缺席和跨 DST 转换。先在 UTC 生成 5 分钟占用格，再反向生成各时区的输入；独立枚举器检查每天全部可能的格点区间。该样本的所有变更都发生在格点上。全量报表逐字段与冻结 V1 比较，短表与全量的窗口及全程名单相同。两种窗口各 28 个。V1 全量导出 718,043 字节，短表 49,440 字节，减少 93.1%。`--windows-only` 不构造逐段全员名单，适合先找候选；需要查缺席和交接时仍可用全量报表。

[实测三次耗时和字节数](evidence/scale-v3.json)包含启动新进程、解析 JSON、求解及文件导出。该次运行 V1 全量、当前全量、当前短表中位值为 0.135、0.106、0.083 秒；机器负载和数据中的重复时间都会影响计时。[独立工作流审查](reviews/workflow-v1.md)检验了太平洋区域的 45 分钟偏移、空档、整日跳过和错误写入保护。这些都是合成排练记录，目前没有合唱团使用调查。

如需重做历史对照，从本项目目录运行下列命令，导出 V1 的 `choir.py`，再将该文件路径传给 `measure.py --baseline`。未指定基线时仍会执行独立枚举和全/短表对照。

```sh
git show 009d1f232bc52e0f98e06d2cab02e114fcb45630:interval-choir--33f78d6c--p12/choir.py > /tmp/interval-choir-v1.py
python -B measure.py --baseline /tmp/interval-choir-v1.py
```

日历输出遵循 RFC 5545 的 UTC 日期时间、CRLF 与 75 字节折行、TEXT 转义以及 VEVENT 必需字段。第三方解析器只在核验时使用，日常执行没有新增包依赖。[格式规范](https://www.rfc-editor.org/rfc/rfc5545#section-3.1) · [复验测试](test_handoff.py)
