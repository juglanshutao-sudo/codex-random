# Pocket Linker · 口袋静态链接器

把若干小型 JSON 对象链接成一张 32 位地址空间内的连续镜像。每个重定位字段都有一行 map 记录，可以从原对象追到所选符号、加数、写入地址和最终字节。适合系统课演示一个库的弱实现为何会被另一个对象替换，以及同一对象内对这个弱符号的引用最后指向哪里。

项目编号 `20261201-7c41e938-P15`，G 类基础系统。Python 3.10+，仅用标准库。在本目录运行以下命令。输出目录须已存在。

```bash
python3 linker.py examples/driver.json examples/fallback.json examples/override.json \
  --base 0x101 -o /tmp/pocket-demo.zip
python3 -m zipfile -e /tmp/pocket-demo.zip /tmp/pocket-demo
od -An -tx1 -v /tmp/pocket-demo/image.bin
python3 -m json.tool /tmp/pocket-demo/map.json
```

示例镜像有 34 字节。其 SHA-256 为 `741dfbcae79e6932490ac81562d9ed31fbea4f93d41b7cc9f2d4a2d898d93eae`。可以直接取用本次链接产生的[原始镜像](evidence/image.bin)、[完整 map](evidence/map.json) 或 [ZIP](evidence/demo.zip)。

## 对象格式与链接规则

顶层必须含 `object` 与非空的 `sections` 数组，`symbols` 和 `relocations` 可省略。所有位置、加数、对齐均用 JSON 十进制整数，命令行基址支持 `0x` 十六进制。名称为 ASCII 标识符，首字符可为字母、下划线、点或美元符号，其余位置也可用数字或短横。下例是一个可独立链接的完整对象。

```json
{
  "object": "loop",
  "sections": [{"name": ".text", "align": 2, "hex": "90 00"}],
  "symbols": [{"name": "top", "binding": "local", "section": ".text", "offset": 0}],
  "relocations": [{"section": ".text", "offset": 1, "type": "PC8", "symbol": "top", "addend": 0}]
}
```

- **布局。** 按命令行对象顺序和各对象中的节声明顺序发现节名。同名节在输出中成组，各贡献段仍按对象顺序排列。每段绝对起始地址须整除其对齐量，`align` 默认为 1，必须是 1 至 2³² 间的二次幂。空隙补零，含首段对齐造成的空隙。文件偏移 0 对应 `--base`，默认为 0。
- **字节与标签。** `hex` 使用连续成对的十六进制数字，字节之间可有 ASCII 空白，允许空节。节内标签偏移在闭区间 [0, 节大小] 内，也可标记尾后位置；计算出的绝对地址须仍在 0 至 2³²−1 内。一个对象内每个节名和每个符号名都须唯一。不同输入对象的 `object` 标识也须唯一。
- **符号绑定。** 先找引用对象自己的 `local` 定义，再找公开定义。一个 `strong` 压过所有同名 `weak`。有多个弱定义时取命令行靠前者。两个同名强定义或未解析引用都报错。在定义弱符号的对象内引用同名符号，同样会绑定最终胜出者。map 的 `selected` 标志可辨认被覆盖的定义。局部定义只在所属对象内可见。
- **重定位。** `S` 是所选标签地址，`A` 是显式有符号加数，省略取零，`P` 是修补字段首字节地址。ABS8/16/32 用无符号小端编码 `S + A`，PC8/16/32 用有符号小端编码 `S + A − P`。例如上面的 loop 镜像为 `90 ff`。需要以下一字段为基准时，可对宽度为 W 字节的字段给出 `addend = -W`。原占位字节可非零，其中内容不会加入计算。
- **诊断与发布。** 字段必须全部位于对应输入节内，同一节的修补范围不得重叠。绝对值和位移超出指定字段的整型范围即失败。总镜像最多 16 MiB。重复 JSON 键、未知字段、分数及布尔型偏移均拒收。诊断写 stderr，退出码 2。镜像与 map 封装到同一临时 ZIP 后同目录原子替换目标。相同输入、基址和顺序产生完全相同的 ZIP。错误输入或替换失败时已有目标保留。并发发布到同一路径时，以最后一次成功替换的完整包为准。

## 手算三对象算例

按快速开始的命令构建。初始地址为 `0x101`，第一个贡献段需要 4 字节对齐，所以文件的头三个字节为零。表内地址为十六进制。

| 贡献段 | 对齐 | 前置补零字节数 | 起始地址 | 节内字节数 |
|---|---:|---:|---:|---:|
| driver .text | 4 | 3 | 104 | 8 |
| fallback .text | 8 | 4 | 110 | 5 |
| override .text | 4 | 3 | 118 | 4 |
| driver .rodata | 4 | 0 | 11c | 2 |
| fallback .data | 4 | 2 | 120 | 3 |

| 来源与目标 | S | A（十进制） | P | 算得的值（十进制） | 写入字节 |
|---|---:|---:|---:|---:|---|
| driver → handler（强定义） | 118 | +1 | 105 | 281 | 19 01 |
| driver → flag | 120 | 0 | 108 | 24 | 18 |
| driver → 自己的 cell | 11d | 0 | 10a | 285 | 1d 01 |
| fallback → handler（强定义） | 118 | 0 | 110 | 8 | 08 00 |
| fallback → start | 104 | −1 | 113 | −16 | f0 |
| fallback → 自己的 cell | 122 | 0 | 121 | 290 | 22 01 |
| override → 自己的 cell | 11b | 0 | 119 | 283 | 1b 01 |

手算得到的完整镜像如下。

```text
00 00 00  a1 19 01 b2 18 c3 1d 01  00 00 00 00
08 00 91 f0 7f  00 00 00  ee 1b 01 ed  54 00 00 00  d1 22 01
```

再用同一基址只链接前两个输入。此时 `handler` 来自 fallback 的弱定义，地址为 `0x112`。driver 的 ABS16 写入 `13 01`，fallback 内部的 PC16 写入 `02 00`。这两个变动分别检验跨对象和对象内部的绑定。

## 参照、迭代与复现

立项比较过跨对象链接与历史项目 Jump Foundry 的单元内分支伸缩。此处保留输入节、符号表及修补记录作为主要学习材料。格式使用自定义 JSON 与无头 flat binary，教学地址模型只覆盖显式加数的六种字段，范围止于静态链接；执行、ELF 解码、动态装载及归档库提取均未实现。

| 批次预研参照 | 实际查阅与取舍 |
|---|---|
| [LLVM lld ELF Relocations.cpp](https://github.com/llvm/llvm-project/blob/HEAD/lld/ELF/Relocations.cpp) | 预研通过 GitHub 连接器查看源码开头，识别重定位扫描与最终写入的区分。这里先确定贡献段与符号，再逐字段校验和写入。 |
| [mold README](https://github.com/rui314/mold/blob/HEAD/README.md) | 阅读开头的多对象链接与性能背景。这里把可重复的对象顺序与手算结果作为目标。 |
| [Wild README](https://github.com/wild-linker/wild/blob/HEAD/README.md) | 阅读开头的体系结构及兼容性范围。本项目自定 `P`、小端位宽与溢出行为，读者可由协议重算。 |

[查阅记录及 blob SHA](references.json) 标明预研所见范围。以上外部项目未在本次运行，也未引入其代码或素材。

**V0。** 首先验证首字节基准和负位移。四字节样条在 `P=0x43` 回指 `0x40` 应写 `fd`，前向加 −1 的字段写 `02`。脚本还试了 PC8 两端及其相邻的两个非法值。见 [V0 源码](evidence/v0.py) 与[运行输出](evidence/v0.txt)。

**V1。** 完整流程覆盖解析、分组布局、强弱与局部作用域、字段回填和原子打包。单元校验涵盖全部六种字段的两端和端外值、重叠和越界、32 位地址空间顶端、重跑确定性、链接失败与发布失败后原文件保全。独立验算器不导入链接器，逐地址填充内存、针对每次引用独立扫描候选定义、用 struct 写位型，再检查公共 CLI 的归档。固定种子生成 64 个三对象案例，包括 384 次节安置和 1,152 个修补。种子覆盖的小样本及定点反例都可复跑，大型真实对象与平台 ABI 兼容性在本版范围之外。

```bash
python3 -B evidence/v0.py
python3 -B -m unittest -v
python3 -B oracle.py
```

[边界与命令行测试记录](evidence/v1-tests.txt) · [独立验算记录](evidence/oracle.txt) · [示例命令输出](evidence/demo.txt)

## 检查已保存的镜像

保留原对象及其链接顺序，再运行下面的命令。不带 `--address` 时核对整个包。附加地址时，核对成功后给出该地址的来源、所属节和最终字节。

```sh
python3 -B inspect_bundle.py evidence/demo.zip examples/driver.json examples/fallback.json examples/override.json --base 0x101 --address 0x106
```

示例中的 `0x106` 是 driver 对 handler 引用的第二个字节。override 的强定义位于 0x118，显式加数为 1，ABS16 写入小端 19 01，原字节 00 因而变成 01。候选列表同时标出 fallback 的弱定义为何被覆盖。查询 `0x121` 可追到原字节 d2，并区分三个对象各自的私有 cell；查询 `0x101` 可看到使首段对齐的补零，查询 `0x104` 返回节内未修改的 a1。[0x106 完整回执](evidence/address-106.json) · [0x121 完整回执](evidence/address-121.json)

**V2 · 链接路径诊断。** 原作者依据 P05 的独立审查，使用文件身份判断输出是否覆盖输入。对成环输入或输出的系统错误均返回 2，并保留原路径。复现使用临时目录内自指的符号链接，覆盖已有循环输出和新输出两个方向。[独立评审](reviews/p05.md) · [回归测试](evidence/v2-tests.txt)

**V3 · 从归档反查字节。** 验证器读取原对象，共用对象格式解析，另行计算布局、候选集合、字段编码及 map 的每一列。先逐字节验算落盘镜像，再核对完整 map 的字段和值类型。即便同时篡改镜像和 map 中的 SHA-256，仍会报告第一个不一致地址。原对象、基址和顺序是该检查的依据。运行测试时同时覆盖缺少 map、损坏的 JSON、错误绑定和数值字段改成布尔值。[10 项测试](evidence/v3-tests.txt) · [64 例差分验算](evidence/v3-oracle.txt) · [GNU ld 实测复跑](evidence/v3-gnu.txt)

原作者 /root/p15 实现链接器、V2 路径修正并留下 V3 验收用例。接手者 /root/finish_d 实现归档验证器、补全使用说明并重跑验收。P05 的评审针对原基线。

[独立评审与复验](reviews/README.md)
