# 磁带翻面单

把已经定好顺序的演出或合辑分到一盒磁带的 A/B 面。给出逐曲起讫、曲间空白、翻面点、两面余量和可导入 Audacity 的定位标签。若带长不足，录制单会列出每个分界的超时量，以及全局最少要增加的每面时长。

## 先排一盒 C30

需要 Python 3.10 或以上，仅用标准库。以下命令均在本目录运行。

```sh
python3 sidebreak.py examples/night-ferry.json --all
```

这场虚构的河港演出有八首曲、两组连奏。第 4 曲《过江》后翻面，A 面占用 14:27.000，余 33.000 秒；B 面占用 14:09.125，余 50.875 秒。第 2、6 曲之后均有同组曲目，任何带长都保留这两个连接。[完整录制单](evidence/recording-sheet.txt)

1. 复制 [示例曲单](examples/night-ferry.json)，将 `tracks` 按演出顺序填好。时长从实际音源或工程读取。
2. 在 `sides` 填每面容量、首尾留白，或在命令中用 `--stock C45` 临时将两面各设为 22:30。工厂和空白带的具体可录入时间应自行确认。
3. 打印录制单或将输出重定向到文本文件。按每面的起点排入曲目。翻面后计时从该面的零点重新开始。
4. 导入每面标签，分别制作连续母带。若计划在 DAW 内渲染首尾静音，可用附带的 WAV 校时工具核对导出长度。

```sh
python3 sidebreak.py examples/night-ferry.json --format labels-a > side-a.txt
python3 sidebreak.py examples/night-ferry.json --format labels-b > side-b.txt
python3 sidebreak.py examples/night-ferry.json --format json > plan.json
python3 sidebreak.py examples/night-ferry.json --stock C24
```

C24 每面只有 12:00。最接近的分界仍在《过江》之后，A 面超 2:27.000，B 面超 2:09.125。两面的预算同时增加时，所需最小增量是 2:27.000。若只改某一面的容量，修改该面的 `capacity` 并重算。[逐界证词](evidence/over-capacity.txt)

## 输入约定

| 字段 | 录入方法 |
| --- | --- |
| `title` | 合辑名，单行文字。 |
| `sides.A`、`sides.B` | 均需给出正数 `capacity`。可选 `head`、`tail` 计入占用，默认零。使用 `--stock` 仍保留首尾设置。 |
| `tracks` | 至少一首。每首有 `title`、正数 `duration`。重名曲可用总曲序区别。双面录制要求每面均有曲目。 |
| `default_gap` | 相邻曲目之间计划额外加入的空白，默认零。 |
| `tracks[].gap_after` | 覆盖本曲与下曲之间的默认间隙。选择在这里翻面时，此间隙省去，不在任一面重复插入。最后一曲的额外停顿请填 `B.tail`。 |
| `tracks[].group` | 连续曲目的同一非空组名会保护内部所有分界。组内也可有非零间隙。各自独立的乐段应使用不同组名。 |
| 所有时间 | JSON 字符串 `分:秒` 或 `分:秒.小数`。分钟 1 至 6 位，秒 00–59，小数最多三位。如 `"2:07.5"` 为 127.500 秒。 |

输入是 UTF-8 JSON。也可将文件导向标准输入，如 `python3 sidebreak.py - < examples/night-ferry.json`。未知字段、重复键、分离的同名曲组都会给出错误。音源自带的静音或尾音算入 `duration`，已经包含的间隔在 `gap_after` 填零。重叠交叉淡化应先渲染成一个连续段或填写切分后互不重叠的时长并锁组。磁带透明引带不能录音，预算使用可录磁带长度；若已在实测容量中扣除同一段余量，请勿再计入首尾留白。

## 如何选择翻面点

对每一个相邻曲间边界，遇到同组就标成锁定。其余边界分别计算两面的「容量 − 首留 − 曲目 − 面内间隙 − 尾留」。在虚构的样例中，0:04.500 的跨面间隙被省去，两套连奏内的间隙均得到保留。

- 有可录方案时，选两面余量差绝对值最小者。平手时选较小余量更大者，再平手选较早翻面。
- 全部超时时，先最小化单面最大超时，再最小化超时之和，随后沿用余量和平手规则。所有合法分界均可从录制单重算；其中最小的最大超时即两面同加容量的下界。
- 只有单曲或全程同组时，程序报告无法形成两个非空节目。加长磁带无法创造曲间边界。可用 `python3 sidebreak.py examples/continuous.json` 验证。

累积曲长和完整节目总长各求一次，每个分界只需常数次整数运算。产生所有候选和选中的录制单共耗 O(n) 时间与空间。机器输出版本为 1，时间字段后缀为 `_ms`。正常可录退出码 0，无法双面录入为 1，输入或文件错误为 2。无解时导出标签会返回 1 并保持标准输出为空，诊断写往标准错误。

## 交付母带

在 Audacity 中为两面各建一个工程，将对应标签文本通过“文件 → 导入 → 标签”导入。文本的三列分别是以秒计的起点、终点、曲名，以制表符分隔。曲序与归属、尾音和首尾静音由制作者播放复核。[标签规范](https://manual.audacityteam.org/man/importing_and_exporting_labels.html)

```sh
python3 check_masters.py examples/proof.json examples/proof-A.wav examples/proof-B.wav
python3 check_masters.py examples/proof.json examples/proof-short.wav examples/proof-B.wav
python3 check_masters.py examples/proof.json examples/proof-short.wav examples/proof-B.wav --tolerance-ms 1
```

将文件名换成实际曲单和导出的两份 PCM WAV。计划中的首尾留白须包含在送检 WAV 中。若在磁带机上手动留出空白，可仅使用录制单核时。校验读取数据区和采样率，以整数交叉相乘比较采样帧长度。默认零容差，可用整数毫秒设置允许偏差。实际长度一旦超出面长，即使在容差内，仍报告超时。此检查只核实长度，内容错序或等长误替换需要试听。示范 WAV 为程序生成的静音片段，分别为 640、720、639 帧，8 kHz，单声道 8 位。[通过实例](evidence/wav-pass.txt) · [少一帧实例](evidence/wav-short.txt)

## 验证与来源

```sh
python3 study/probe.py
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

登记前原型对照 9,360 张小合辑。正式计时算法另与逐曲播放的独立时钟对照 1,168 种输入。实物录音、DAW 导入和工厂交付未实测。[V0–V3 记录](evidence/versions.md) · [制作规范、三款同类工具及许可说明](study/research.md)

原创实现、示例曲名、虚构时长和合成 WAV 采用 [MIT 许可](LICENSE)。研究材料以链接和摘要列出，来源页面归相应权利人所有。

[独立评审、问题处理与复验](reviews/README.md)
