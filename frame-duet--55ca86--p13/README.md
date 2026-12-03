# 双向帧谱 · Frame Duet

录音设备分批传来轨名、音符和厂家保留字节。维护者需要把碎片拼回记录、看见每个字段占用了哪些字节，再修改轨名写回。双向帧谱把一份 JSON 格式定义编成可单独导入的 Python 编解码模块。示例同时提供手工设计的掌上乐谱流和实际 SoundFont 预置头记录。

## 三分钟试用

需要 Python 3.8 或以上，仅使用标准库。在项目根目录运行，下面的输出路径可按需更换。

```sh
python3 duet.py compile examples/score-v1.json /tmp/pocket_codec.py
python3 duet.py inspect examples/score-v1.json examples/pocket.score --chunk 1
python3 tools/replay.py /tmp/duet-session
python3 tools/verify.py
```

编译器报告单帧占 2–131 字节，展开操作的保守上界为 133。检查器按一个字节一次送入三条记录，分别恢复 Reed、三枚音符和设备心跳，范围为 [0,7)、[7,22)、[22,24)。第二枚音符的 delta 是 96，位于 [13,15)。每个范围都是从文件起点计算的半开区间。完整输出可查 [字段轨迹](demo/field-trace.json)。

演示脚本把 Reed 改为 Celesta，再删去最后一枚音符。写回后轨名字节数从 4 变为 7，音符计数从 3 变为 2。三条记录尾部依次保留 e7、a5、80。重新打开输出的实际文件可继续编辑。[修改前后对象及十六进制](demo/edit-session.json) · [改好的二进制流](demo/edited.score)

## 编辑自己的记录

```sh
python3 duet.py inspect examples/score-v1.json examples/pocket.score --chunk 2 --values > /tmp/duet-values.json
python3 duet.py encode examples/score-v1.json /tmp/duet-values.json /tmp/duet-copy.score
cmp examples/pocket.score /tmp/duet-copy.score
```

用编辑器打开 /tmp/duet-values.json。第一条记录的 body.title 是文字的十六进制表示，Reed 对应 52656564，Celesta 对应 43656c65737461。修改这个值，保留 vendor，重复 encode 与 inspect。派生字段 size 和 count 可省略。即使保留旧数值，写入器也会按照所属负载的字节数或数组元素个数重算。没有所属负载的整数由调用者提供。未知对象键、非配对十六进制、不受支持的标签以及越界音高都会触发错误。

### 作为库接入

将 generated/score_v1.py 单独复制到调用程序旁。它含有编译好的字段指令、流式解码器及编码器，导入时只会用 Python 标准库。

```python
from score_v1 import decoder, encode

d = decoder()
assert d.feed(bytes.fromhex("0104")) == []
frame, = d.feed(bytes.fromhex("52656564e7"))
d.finish()
assert frame["value"]["body"]["title"] == "52656564"
frame["value"]["body"]["title"] = b"Celesta".hex()
assert encode(frame["value"]).hex() == "010743656c65737461e7"
```

feed 返回本次已完成的记录。空块可随时送入；一个块可完成多帧。finish 在干净的帧边界成功，在字段中途报告实际 EOF、字段路径和所缺字节数。错误或 finish 之后需新建解码器。若单次 feed 在有效帧之后读到坏帧，异常的 completed 属性保留该次调用已完成的帧。diagnostic.spans 给出坏帧中已读完字段的位置。

## 写一份格式

下面的格式含一字节计数，随后是最多 16 字节的原始数据，最后保留两个厂家字节。

```json
{"name":"patch","fields":[
  {"name":"n","type":"u8"},
  {"name":"data","type":"bytes","size":"n","limit":16},
  {"name":"vendor","type":"bytes","size":2}
]}
```

| 字段 | 解码与编码契约 |
|---|---|
| u8，u16be/le，u32be/le | 无符号定宽整数。min、max 为可选闭区间。固定版本值可设置相同的最小和最大值。 |
| bytes | size 取非负整数，或先前的本地整数名。动态大小必给 limit，返回十六进制字符串。 |
| array | count 同 size；fields 描述每个元素的本地字段序列。动态计数由数组所有。 |
| switch | on 指向先前的本地整数。cases 以规范十进制标签为键，各自包含字段列表。空分支可写空列表。对象保存选中分支的数据。 |

字段名是 ASCII 标识符，同一层不可重名。字节数、计数和标签只引用同一作用域中已读取的整数。每个派生整数只允许一个长度所有者。分支内部可以使用自身先前定义的字段。编译器拒绝前向依赖、重复 JSON 键、未知参数、不可表示的标签、超出大小或展开工作预算的嵌套。静态上界采用分支最宽情形和数组最大长度。根帧至少消耗一字节，格式嵌套最多 16 层、每帧最多 1 MiB 和 65,536 次展开工作计数单位。范围不含校验和、位域、变长整数和文件内指针；实际 SoundFont 样本提供的是已取出的 phdr 层。

schema.py 将声明正规化成带宽度、字节序、标签表、作用域以及界限的字段指令。生成文件嵌入这份指令和独立运行时。读取器在字段间保留生成器栈，对跨块的单个字段累积未满的字节。写入器先验证本地负载并量取派生值，再准备树的各字段字节，最后合并结果。CLI 普通 JSON 数组模式会收集完整输入。长时间采集可用 inspect --jsonl，也可用库的 iter_stream(IR, source) 依次取帧。

## 比较协议版本

```sh
python3 duet.py compare examples/score-v1.json examples/score-v2.json --alphabet 000102 --max-bytes 8
python3 duet.py compare examples/score-v1.json examples/score-v2.json --alphabet 000102 --max-bytes 8 --budget 4
```

比较使用“恰好一帧，且消费整个输入”的单向可读性。第一个命令按长度、再按字节序枚举，在尝试第 5 个候选时找到 00 00。旧版将其读为心跳和保留字节；新版在 $.body 的偏移 1 遇到停用的标签 0。第二个命令返回 incomplete、下一个待查候选和退出码 2。若在声明界内查完，状态为 exhausted-within-bound。见证或查完均退出 0，输入错误退出 1。只需比较解码成功与否的场景可直接用此命令；字段意义的变化须核对两版轨迹。验证器额外枚举全 256 字节字母表下的空串与全部单字节串，独立确认本例不存在更短见证。[见证和两侧的帧轨迹](demo/v3/compatibility.json)

## 真实样本与验收

```sh
python3 duet.py inspect examples/sf2-phdr.json data/presets.phdr --chunk 3 --values
python3 versions/v0/probe.py
python3 tools/verify.py
python3 tools/verify_witness.py
```

TimGM6mb 样本来自真实的 38 字节 SoundFont 预置头。八条记录的小端字段通过 Python struct 的独立布局逐项核对，原始的名称缓冲区和保留参数全部往返一致。源码与自制示例采用 [MIT](LICENSE)，第三方数据附 [来源、许可和提取方法](data/README.md)。[预置记录解码结果](demo/real-presets.json)

五个短帧穷举全部 106 种切分。手写逐字段读取器与生成器的对象、字节区间完全相同。较大测试向 250 条记录组成的同一条 8,556 字节流施加 20 组确定种子的随机切分。验证还包括空流、零长字段、粘包、多字节整数中断、错误标签、截断、编辑后重算、有限枚举预算、12 个坏声明和单模块独立导入。[原始结果](evidence/v1-verification.json) · [阶段与剩余差距](ITERATIONS.md)

## 设计参照及适用需求

- Kaitai 的序列化指南说明了用户对编辑既有文件与从零生成文件的需求，讨论修改后的一致性校验。这里将计数归给唯一负载，直接支持这两种工作流。Kaitai 覆盖位字段、实例与偏移定位；双向帧谱针对有界顺序记录。[Kaitai Serialization Guide](https://doc.kaitai.io/serialization.html)
- Construct 的入门页以格式组合器对同一套定义做 parse 和 build，示例展示字段值如何映射为容器。本项目沿用一次定义、两向操作的接口思路，并把暂停读取和可读性反例暴露给调用者。Construct 的适配器与通用组合子覆盖面更宽。[Construct Introduction](https://construct.readthedocs.io/en/latest/intro.html)
- EverParse 将解析与序列化的逆关系和字节表示唯一性分别处理，并通过 F* 验证生成实现。这里据此分开测试对象解析、保留字节和原样重编，只提供可复现实验和有界枚举覆盖。类型和内存安全的形式证明超出本项目范围。[EverParse 论文及摘要](https://www.microsoft.com/en-us/research/publication/everparse/)

### 复核帧分界差异

运行下列命令会生成一份可重开的 JSON 报告。old.frames 与 new.frames 各列出该侧完成的全部帧、对象和字段字节区间。若完成前缀之后出错，error 给出损坏记录中的已读字段、失败路径及全流偏移。成功单帧另可通过原有的 frame 键读取。

```sh
python3 duet.py compare examples/compare/old-wide.json examples/compare/new-narrow.json --alphabet 00 --max-bytes 2 > /tmp/duet-boundaries.json
python3 tools/verify_witness.py
```

00 00 在旧版是一条 16 位采样，新版则是两条 8 位采样。三组修订前、修订后导出物保存在 [见证证据](evidence/v2)。


## 实时采集、导出和重开

inspect --jsonl 在完整字段到齐后立即输出一行紧凑 JSON 并刷新 stdout。input 写作 `-` 即从设备管道或标准输入读取。默认输出字段路径和完整区间；加 --values 可得到编码器的逐行输入。以附带的真实预置记录走完采集与重开：

```sh
python3 duet.py inspect examples/sf2-phdr.json - --jsonl --values --chunk 7 < data/presets.phdr > /tmp/duet-presets.jsonl
python3 duet.py encode examples/sf2-phdr.json - /tmp/duet-rebuilt.phdr --jsonl < /tmp/duet-presets.jsonl
cmp data/presets.phdr /tmp/duet-rebuilt.phdr
python3 duet.py inspect examples/sf2-phdr.json /tmp/duet-rebuilt.phdr --jsonl --values --chunk 1 > /tmp/duet-reopened.jsonl
cmp /tmp/duet-presets.jsonl /tmp/duet-reopened.jsonl
```

encode --jsonl 在目的文件所在目录建立临时文件，逐条验证，全部成功后替换目标。每行应为一个 UTF-8 JSON 对象，空行会报错；空输入代表零帧。行号从 1 开始。内存用量取决于单条 JSON 行、记录大小和读取块大小。编码需要临时磁盘空间保存完整输出。[实际八行对象](demo/v3/presets-values.jsonl) · [重建的 304 字节样本](demo/v3/rebuilt.phdr)

流式输出中，坏帧之前已经完成的每条记录都保留在 stdout，错误详情写到 stderr，进程退出码为 1。即时追踪时应同时检查退出状态。以下例子先成功输出区间 [0,2) 的心跳，接着在 $.body.notes[0].delta 读到 EOF，错误偏移为 5。

```sh
printf '\000\347\002\001\000' | python3 duet.py inspect examples/score-v1.json - --jsonl > /tmp/duet-prefix.jsonl 2> /tmp/duet-error.json
```

Linux 下运行 `python3 tools/verify_stream.py` 可复验在管道尚未关闭时首帧已可读、同一输入块末尾故障保留全部有效行、真实记录重开、写入错误保留原文件，以及固定 4 KiB 输入块的内存测量。每个规模和格式启动独立 Python 进程，通过 /proc/self/status 的 VmHWM 记录进程驻留内存峰值，输出到普通文件后再次解析并核对条数和字节偏移。测试输入为重复的合法两字节心跳；数字会随 Python 与运行环境而异。

| 本次输入规模 | JSON 数组峰值 | JSON Lines 峰值 |
|---|---:|---:|
| 512 帧 | 13,568 KiB | 11,300 KiB |
| 32,768 帧 | 169,728 KiB | 11,304 KiB |

两种模式使用各自常规输出格式，数组含缩进且整组序列化，JSON Lines 紧凑且逐条刷新。测量涵盖读取、解码和序列化。[实测原始数据和错误轨迹](evidence/v3/stream-results.json)
