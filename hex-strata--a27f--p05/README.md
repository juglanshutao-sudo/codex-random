# Hex Strata · 固件档案地址核对

把一组字节寻址的 Intel HEX 归档文件按给定顺序叠合，查看每处空洞、重复和冲突。归档员可以提取一个有限地址窗口，把选中的字节和选择依据保存在同一 ZIP 中。示例以一张校准表与一份修改记录为原料。

批次 `20261201-a27f6d49`，槽位 P05，类别 C，负责人 `/root/p05`。需要 Python 3.10 及以上，无第三方运行依赖。运行示例和测试的工作目录是本目录。

## 试用

```sh
python demo.py
python hexstrata.py inspect examples/calibration.hex examples/revision.hex
python hexstrata.py export examples/calibration.hex examples/revision.hex \
  --start 0x10000 --end 0x10006 --fill 0x2e --policy last --output bundle.zip
python hexstrata.py verify bundle.zip examples/calibration.hex examples/revision.hex
python -m zipfile -e bundle.zip extracted
python -m unittest -v
```

在 `0x10001` 两行都写下 `42`；在 `0x10002`，校准表第 2 行的第三个字节是 `43`，修改记录第 2 行的第二个字节是 `58`。窗口最后一个有数据的地址是 `0x10005`。选择 `last` 后得到 `41 42 58 2e 2e 4d`。默认 `error` 在窗口内的第一个异值冲突处退出，相等的重复字节可以通过；`first` 保留第一次写入。同文件内相同地址的多条记录使用出现顺序。输入顺序由命令行决定。

## 操作与结果

- `inspect` 在标准输出按地址输出 JSON Lines。省略窗口时覆盖最小到最大已占地址，空输入镜像的默认窗口为 `[0,0)`。显式窗口使用 `--start` 和 `--end`，两端都要提供。所有地址可用十进制或带 `0x` 前缀的十六进制。
- `export` 要求显式闭开窗口，最大 64 MiB。默认为空洞填 `0xff`。冲突拒绝只影响所选窗口；每份文件仍须完整通过语法和校验检查。
- ZIP 中 `image.bin` 的第 0 个字节对应窗口起点。`audit.jsonl` 的 `header` 记录策略、填充值和窗口，`source` 记录顺序编号、文件名、原始文件 SHA-256，`entry` 保留 03/05 起始地址记录的原始大端值。相同文件名按编号区分。
- `range` 的 `start/end` 为闭开区间，状态是 `single/agree/conflict/hole`。`origins` 为每次写入的三元组 `[输入编号, 原文件行号, 记录数据内起始偏移]`。文件编号和偏移从 0 起，行号从 1 起。相邻地址的偏移递增。`winner` 是来源列表的下标，空洞与尚未解决的冲突记为 `null`。
- 每条 `conflict` 都列出具体地址及全部 `offers`，每项在来源三元组后附十进制字节值。`summary.counts` 按状态统计地址数，导出摘要另附镜像 SHA-256。新 ZIP 经临时目录构建后以硬链接原子发布，目标文件系统需要支持同卷硬链接。已有同名输出保留。成功退出码为 0，输入、窗口、策略或文件系统错误为 2。
- 可处理不排序的记录。每份文件独立以零基址和线性模式开始，最近的 02/04 持续生效。02 段地址为 `(segment << 4) + ((offset + i) % 65536)`，04 线性地址为 `((upper << 16) + offset + i) % 2**32`。03/05 属于元数据。必须有且仅有终止 EOF，允许空行、大小写十六进制和 LF/CRLF。行内空格、BOM、注释、未知类型、控制记录中非零偏移均报错。未显式声明地址模式且跨越 0xffff 的记录按线性模式解释。
- 采用记录级起止事件扫描。4 GiB 间隔为一行空洞；计算与存储随输入记录及实际重叠增长。输入总量上限为 128 份常规文件、64 MiB 原始文本和 250,000 行。输出的详细程度随实际冲突数量增长。工具使用文件中的字节地址；特殊器件的字寻址、指令打包、编程器行为需要调用方提供器件信息。

## 依据与对照

| 查阅材料 | 观察 | 在本项目中的检验与边界 |
| --- | --- | --- |
| [Keil 支持案例](https://www.keil.com/support/docs/2666.htm) | Bootloader 与应用的合并、裁剪、空洞填充是真实发布工作流。 | 两份文件按限定窗口重建；示例保存了每次覆盖选择。本项目侧重离线归档溯源。 |
| [Python IntelHex 合并文档](https://python-intelhex.readthedocs.io/en/latest/part2-6.html) | 出现地址重叠可报错、保旧或取新。 | 示例分别走三条策略；本工具将同值重叠记为 agree。IntelHex 的 error 针对重叠本身，两者语义有别。 |
| [Microchip Hexmate 格式说明](https://onlinedocs.microchip.com/oxy/GUID-C3F66E96-7CDD-47A0-9AB7-9068BADB46C0-en-US-4/GUID-DF9E479D-6BA8-49E3-A2A5-997BBA49D34D.html) | 给出字节数、偏移、六种记录与校验的格式，并说明器件地址单位的差异。 | 单测拒绝长度、校验、类型和结束错误；归档输入采用要求行首冒号的严格子集。 |
| [SRecord Intel 格式手册](https://srecord.sourceforge.net/man/man5/srec_intel.5.html) | 段偏移绕回 64 KiB；线性地址绕回 4 GiB。 | 跨界夹具验证地址和源数据内偏移，覆盖基址切换与文件间重置。 |

以上四项对照均在 2026-12-01 查阅文档。格式校验与选择策略实现为本项目源码。归因清单是否减少人工核对时间尚未开展用户计时实验。

## 验收证据

`examples/` 为原创可重放输入，`demo.py` 展示核对、拒绝、保旧和取新全过程。`test_hexstrata.py` 验证闭开窗口、段/线性绕回、文件顺序、行偏移、同文件覆盖、非法输入和保留已有输出。`evidence/v0.txt` 是稀疏跨度技术试验，`evidence/v1-demo.txt` 为完整流程输出，`evidence/v1-tests.txt` 为 CLI 测试记录；各阶段文件清单以 SHA-256 冻结。

## 存档复验与互操作

交付的 [六字节示例包](evidence/calibration.zip) 可直接用下列第一条命令重放。提供创建时的原文件及顺序；文件名和原始内容哈希属于审计记录。工具逐行重算来源、范围、候选与获选写入，逐块核对 ZIP 内二进制，验证最终摘要。输出包括复验窗口、字节数及来源数量。仅修改行尾、调换输入顺序、改动其中一个来源偏移，都会使复验失败。此流程验证包与手边原件的一致性，原件的真实性由归档者确认。

```sh
python hexstrata.py verify evidence/calibration.zip examples/calibration.hex examples/revision.hex
python evidence/compare.py
# 在已有 IntelHex 2.3.0 的环境中同时检验参考合并策略
python evidence/compare.py --intelhex
```

V3 改为固定 ZIP 成员时间戳，在同一运行时重复导出可得到字节完全相同的 ZIP。复验只接受两个预期成员并流式处理，输出保留在压缩包中。[实际比较](evidence/v3-comparison.txt) 使用 GNU objcopy 2.44 将五段原始数据转换成 Intel HEX，共 36,776 字节，包括跨 64 KiB 与跨 1 MiB 的样本。全部窗口还原后逐字节等于原件。Python IntelHex 2.3.0 在示例的 ignore/replace 两种策略上给出相同二进制。`evidence/compare.py` 包含固定种子、地址与完整生成命令。参考包来自 PyPI 的 intelhex-2.3.0-py2.py3-none-any.whl，SHA-256 为 `87cc5225657524ec6361354be928adfd56bcf2a3dcc646c40f8f094c39c07db4`。

[研发阶段与审查回执](docs/stages.md)记录各轮变化。示例采用人为校准数据，无硬件依赖。归档核对围绕标准字节寻址文件；器件专用的字宽和字地址映射需要另行确认。
