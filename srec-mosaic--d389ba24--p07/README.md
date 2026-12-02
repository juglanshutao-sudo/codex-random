# 地址拼片 · S-record Mosaic

把独立导出的 Motorola S-record 地址片段合并成稀疏交付文件。合并前可以查看每段数据来自哪个文件的哪一行、重叠字节是否完全相同，以及各文件给出的程序入口。适用于需要在主机侧验收多个地址片段的文件维护人员。运行仅需要 Python 3.10+ 标准库。项目负责人为 /root/p07。

## 试一次跨 64 KiB 边界合并

在本目录运行以下命令。两个原创示例分别从 0xFFFE 和 0x10000 提供数据，并在 0xFFFF 对同一个字节给出相同值。输出中的三字节数据跨过 64 KiB 边界，自动采用 S2 记录。

```sh
python mosaic.py audit examples/lower.s19 examples/upper.s28
python mosaic.py merge examples/lower.s19 examples/upper.s28 -o merged.s28 --report sources.json
python mosaic.py audit merged.s28
python mosaic.py audit examples/lower.s19 examples/disagree.s19
```

末条命令返回 2。在 JSON 的 conflicts 中查找地址 65535，可看到两个值及行号。退出码 0 表示可合并，1 表示文件格式、读写或参数值错误，2 表示数据/入口冲突（命令行语法错误也使用 argparse 标准的 2）。冲突不会替换已有镜像。每次先核对进程状态。JSON 的范围均为十进制绝对字节地址，起点含、终点不含。coverage 收录所有重叠和独占地址，input 哈希可核对文件身份。原始示例输出在 [证据目录](evidence/)。

## 格式约定与取舍

- 接受 S0、S1/S2/S3、S5/S6 和 S7/S8/S9、空行及大小写十六进制数码。校验 count、地址宽度、逐行校验和、数据记录总数和元记录顺序。一个输入可有乱序地址，允许数据记录采用不同宽度。多个逻辑模块应分文件输入。
- 根据最高数据地址与入口选择一种足够宽的输出格式。可指定 `--width 16|24|32` 及每条记录的 `--chunk 1..250`，过窄会报错。保留地址洞。源头 S0 由固定 MOSAIC 头替代。多个不同入口须显式给 `--entry 0x1000`，没有入口记录时保持缺省。超出 24 位计数范围时省略可选 count 记录。
- 在解码时，每个地址保存字节值到所有来源行的映射。相同数据共存，不同数据留下逐字节分歧见证。合并连续区间时只拼已有地址。代价随已占用的字节及其来源数增长，适合可容入内存的交付文件。输入文件是逐个整体读入的。没有做芯片烧写或实机测试。
- `--report` 先写、成功后再发布镜像。两个路径分别以同目录临时文件替换。镜像写失败时可能留下已计算的报告，须用退出码及 output_sha256 同时核对。提供的输出路径允许替换原文件。保留数据修订历史应使用新路径。

## 需求依据及三个参照

2026-12-01 实读下列文档。SRecord 的实例直接展示两份加载文件在同一地址给出矛盾值的实际工作流程。这里推断的改进是让交接人员在处理一次失败时能看到所有分歧及行号。没有终端用户访谈。

| 来源 | 查看的能力 | 本项目的取舍 |
| --- | --- | --- |
| [SRecord 合并实例](https://srecord.sourceforge.net/man/man1/srec_examples.1.html)及[格式手册](https://manpages.debian.org/testing/srecord/srec_motorola.5.en.html) | 重叠诊断、记录字段、行数与执行起点 | 一次导出全部冲突，禁止静默覆盖。SRecord 的滤镜、偏移和其他格式仍更全面 |
| [GNU objcopy](https://sourceware.org/binutils/docs/binutils/objcopy.html) | 生成 srec、长度设置、强制 S3 | 实际用 2.44 生成 S3 输入并读回本项目的 S2；这里增加地址来源与入口裁决 |
| [hexrec SrecFile](https://hexrec.readthedocs.io/en/latest/_autosummary/hexrec.formats.srec.SrecFile.html) | 可配置地址顺序、数据一致性和 count 检查 | 使用明确的独立模块规则并对相同字节重叠给行级来源。此项目没有该库的多格式 API |

实现及示例原创。无复制外部程序代码或随仓分发第三方素材。GNU objcopy 是可选的互操作测试工具。

## 复验与版本

```sh
PYTHONDONTWRITEBYTECODE=1 python -m unittest -v
```

V0 用三个手写记录确定跨地址宽度两侧的解码结果和单字节校验损坏，见 [原始输出](evidence/v0.txt)。V1 建立文件到文件合并、全量冲突与稀疏来源索引，并由 GNU objcopy 独立核对导出数据。六项测试涵盖零与最高地址同时出现、入口分歧、边界校验、计数及冲突保全等。环境为 Linux、Python 3.12.14、GNU Binutils 2.44。[测试输出](evidence/v1-tests.txt)

### V2 预检修复与 V3 交接校验

独立评审在 `--width 16` 下复现了预检接受而合并拒绝的问题。两个子命令现共用地址宽度检查，测试在相同跨界文件上验证 16 位均拒绝、24 位均接受。详见 [评审记录](reviews/D.md)。

V3 的 `address_signature` 让下一位接收者用 audit 重开镜像后核对实际地址、内容和入口。换记录宽度、分行、来源顺序都会改变文件哈希，地址映射相同仍得到相同签名。每个连续段也有单独摘要，可定位交接差异。规范为 SHA-256，输入依次为 ASCII 的 SREC-MOSAIC-MAP-v1 和零字节、8 字节大端入口（缺省用 2³²），再逐个升序极大连续段写入 4 字节大端起点、8 字节大端开区间终点和 32 字节段内容摘要。在数据冲突或入口尚待裁决时不计算签名。它用于一致性比对；没有发布者身份认证。

实测将两个输入重排成每条一个字节的 S3，重新打开，两个地址映射的签名逐字节相等。在跨越 4 GiB 稀疏地址洞的测试里，移动一个地址或添加入口均会改变签名。[往返证据](evidence/reframe-proof.txt) · [八项测试](evidence/v3-tests.txt)

[独立评审记录](reviews/) · [版本与交付状态](project.json)
