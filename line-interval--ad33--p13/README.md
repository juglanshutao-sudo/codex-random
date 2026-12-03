# 行号间隙

给定带 DWARF 5 调试信息的已链接 x86-64 ELF 和十六进制链接地址，查询每个地址所在的源码文件、行、列及有效地址区间。适用于持有发布二进制、希望复核指令地址的工程师。Python 标准库直接读取 ELF 节表与行号程序。运行查询无需安装编译器或调试器。

## 从零运行

在本目录执行。查询入口使用 Python 3.8 或更新版本。示例构建还需要 Linux x86-64、GNU Make、GCC、GNU nm、awk 及普通 C 链接环境。

```sh
make demo
# 换用自己的文件；命令行地址和标准输入均按十六进制解释
python3 -B line_interval.py query build/example 0x401106 0x401107 0
printf '%s\n' 401106 401107 0 | python3 -B line_interval.py query build/example
python3 -B line_interval.py rows build/example
```

`make demo` 使用两个独立的 C 翻译单元，以 `-gdwarf-5 -O0 -fno-pie -no-pie` 构建样例，从符号表读取本次构建的 `main` 地址并查询。编译器版本和链接配置会改变地址。下列记录来自保留的 GCC 14.2 样本。

| 查询 | 状态 | 有效区间 | 文件与位置 |
| --- | --- | --- | --- |
| 0x401106 | mapped | [0x401106, 0x40110e) | samples/main.c 第 4 行，第 1 列 |
| 0x40110d | mapped | [0x401106, 0x40110e) | samples/main.c 第 4 行，第 1 列 |
| 0x40110e | mapped | [0x40110e, 0x40111b) | samples/main.c 第 5 行，第 13 列 |
| 0x401105 | unmapped | — | — |

`query` 每个输入输出一行 JSON，保留顺序与重复查询。每个命中包含十六进制起点、排他终点、文件、行列、行表单元偏移和序列号。若多个序列覆盖同一地址，返回 `ambiguous` 及所有命中。行号或列号为零表示生产者未给出该位置的行或列。地址落在映射之外仍返回退出码 0。格式错误、读文件失败或非法地址返回 2，原因写到标准错误。批量输入采用流式输出，错误地址之前的成功记录可能已经输出。

`rows` 保持原始单元、序列、重复地址和终点顺序，逐行导出状态寄存器，地址以十进制 JSON 整数表示。文件路径按行表目录与文件描述符解析，无需源码在本机存在。

## 为什么同一指令会有两行

用 `make v0` 构建固定起点的汇编样本并打印 12 个探针。它在 `0x401000` 先生成第 10 行，再生成第 11 行。第 10 行跨度为零，第 11 行覆盖两个字节。下面是手算的完整映射。

| 半开区间 | 文件与行 |
| --- | --- |
| [0x401000, 0x401002) | edges.c 第 11 行 |
| [0x401002, 0x401004) | edges.c 第 14 行 |
| [0x401004, 0x401008) | 无映射 |
| [0x401008, 0x40100b) | edges.c 第 20 行 |

`0x40100b` 是最后一个 `end_sequence`，该地址无映射。每个普通行仅延伸到同序列下一行的地址。查询再与 ELF 的文件内可执行字节范围求交。索引按起点排序，用二分定位，再利用前缀最大终点检查可能重叠的区间。单个查询的一般开销为一次二分加候选扫描，极端重叠时扫描可达线性。

## 复核与结果

```sh
make test
make verify
make v0
```

`make test` 仅需 Python。完整验证还需要 PATH 中的 GCC、Clang、LLVM 的 llvm-dwarfdump、GNU addr2line、as、ld 和 objcopy。LLVM 参考行输出需要含 OpIndex 的格式，本次使用 LLVM 19.1.7。工具版本见 [versions.txt](evidence/v1/versions.txt)。`make verify` 生成当前机器的独立记录至 `build/verification/`。交付时原始数据在 [evidence/v1](evidence/v1/)。

| 输入 | 编译单元 | LLVM 逐行比对 | 非空区间 | 边界查询 | GNU 文件及行命中比对 |
| --- | ---: | ---: | ---: | ---: | ---: |
| GCC 14.2，多源 C | 2 | 13 | 11 | 24 | 22 |
| Clang 19.1.7，多源 C | 2 | 23 | 21 | 45 | 42 |
| 手写重复地址与间隙 | 1 | 6 | 3 | 14 | 手算 |

每份 LLVM 原始转储与程序发出的行记录并排保存，验证器比较行顺序、单元、序列、地址、文件索引、行列、ISA、discriminator 与瞬态标志。对每个非空区间检查起点、末字节与紧邻的右边界，重合的探针合并。GNU 仅负责实际编译样例唯一归属地址的文件与行。固定汇编样本只有行号段，没有配套的编译单元描述，其 GNU 输出无法提供源码行。GNU 2.44 对 Clang 产物另输出两条 bad file number 诊断，42 个唯一归属探针的实际路径与行均逐项吻合。保留 [Clang 的 GNU 标准错误](evidence/v1/clang.gnu-stderr.txt)、[GNU 原始位置](evidence/v1/clang.gnu.txt)、[固定样本 LLVM 行](evidence/v1/edge.llvm.txt)、[计数](evidence/v1/summary.json) 供复核。

V1 的 6 组独立单元测试还覆盖了重叠单元、瞬态标志清零、未知操作码跳过、两种字符串段、非法目录/文件引用相关边界与截断等读取异常。6 个命令行反例包含 DWARF 4、压缩段、截断 ELF、未链接目标文件及非法地址。错误状态和实际输出见 [单元测试](evidence/v1/unit-tests.txt) 与 [CLI 反例](evidence/v1/cli-errors.txt)。

## 已回收函数和跨段重叠怎么查

`--gc-sections` 可以删除函数指令，但保留对应的 DWARF 行，有时会留下从地址零开始的序列。下面的命令从相同 ELF 中分别查看原始行、实际可查地址及异常原因。

```sh
make demo-audit
python3 -B line_interval.py rows build/overlap
python3 -B line_interval.py query build/overlap 4002 4004 400a 400c
python3 -B line_interval.py audit build/overlap
make verify-loads
```

查询将每条非空行跨度与带 `PF_X` 权限的 `PT_LOAD` 的文件字节区间 `[p_vaddr, p_vaddr + p_filesz)` 求交。跨段行可拆成多个命中区间。只有装载时才补零的尾部从 `p_filesz` 延伸至 `p_memsz`，离线 ELF 不含这部分的指令字节。真实链接于零且这里有可执行文件字节的样本，零地址仍能命中。[ELF 程序头](https://gabi.xinuos.com/elf/07-pheader.html)

`audit` 输出 JSON Lines。首条分别列出可执行与其他装载程序头的编号、权限、文件偏移、虚拟起点和两个终点。之后每个裁剪或整段排除的原始行都有文件行列、单元、序列、原始起止点、保留部分、排除部分和原因。每个保留部分引用与它相交的程序头编号。排除部分进一步区分装载段之外（outside_loads）、无执行权限的装载段（non_executable_load）和可执行段中的补零区域（executable_zero_fill）。若同一地址有多条有效行覆盖，另输出双方来源和精确的重叠子区间。普通 ELF 可能只有首条记录。

演示 ELF 的两个可执行区间分别为 `[0x4000,0x4004)` 和 `[0x4008,0x400c)`。它们之间的四个字节属于只读段。第二段另有四个内存补零字节。两条原始行的交叠横跨只读段，裁剪后的实际查询如下。

| 地址 | 状态 | 依据 |
| --- | --- | --- |
| 0x4002 | ambiguous | 程序头 0 内，第 31、42 行均覆盖 |
| 0x4004 | unmapped | 只读段起点 |
| 0x4008 | ambiguous | 程序头 2 内，两行均覆盖 |
| 0x400a | mapped | 第 42 行已到排他终点，只余第 31 行 |
| 0x400c | unmapped | 可执行段的文件字节在此结束 |

[演示 ELF 的 readelf、nm 与 LLVM 原始输出](evidence/v3/overlap.tools.txt) · [逐段归因](evidence/v3/overlap.audit.jsonl)

双编译器各构建保留全部函数与启用节回收两种产物。启用回收后，GNU nm 均只在测试源码的三个函数中找到 used 和 main，LLVM 仍显示 dropped 的 `[0,0xe)` 行记录。修复前 GCC、Clang 各误报 14 个地址，修复后该区间全部无映射。关闭回收后 dropped 的真实入口命中。真实零起点样本的 0 命中第 11 行，4 和 0xb 均无映射。[改动前后输出](evidence/v2/) · [GCC 回收诊断](evidence/v3/gcc-gc.audit.jsonl) · [Clang 回收诊断](evidence/v3/clang-gc.audit.jsonl)

`make verify-loads` 的 6 份 ELF 共核对 66 个 LLVM 行状态、308 个查询探针。四份 C 程序的 260 个探针还与 GNU addr2line 对照实际位置或未知行状态。两个汇编样本缺少完整编译单元，使用 LLVM 行和 GNU readelf 段区间逐字节推导期望。8 组单元测试另含重叠或相邻可执行段的并集、仅内存尾部与非法程序头。[结果汇总](evidence/v3/summary.json) · [单元测试](evidence/v3/unit-tests.txt)

`audit` 给出 ELF 可执行字节的存在性。仅凭行表与程序头无法证明异常记录的历史原因。若失效的行地址恰与其他真实代码重合，须结合符号表或链接映射区分。这里用同一源码的 GC 开关以及 nm 配对确认了函数回收。

## 支持范围与参照差距

- ELF64 小端 x86-64，ET_EXEC 或 ET_DYN，未压缩且内嵌的调试节。输入始终是链接期虚拟地址。PIE 或共享库在运行日志中的地址需先扣除相应装载偏移。当前双编译器验收使用非 PIE。
- 仅解析 DWARF 5、DWARF32 单元、8 字节地址、无段选择器、每指令一个操作。实现 12 个标准操作码、特殊操作码、end_sequence、set_address 和 set_discriminator。未知扩展按长度跳过，未知标准操作按声明的 ULEB128 参数数跳过。弃用的 define_file 会给出错误。
- 目录与文件描述符支持 string、strp、line_strp、data1/2/4/8/16、udata、sdata 和 block。目录索引从零起，路径与目录使用 Linux 路径语义。MD5 与厂商附加字段可按已知表单消费。其他表单报告行表单元偏移与编码。
- 现代 DWARF 中的字符串索引表、拆分调试、压缩、独立调试文件、ELF 扩展节编号、内联调用栈与函数符号不在本次覆盖范围。不同编译器版本与优化配置可能生成其他表单。JSON 输出显示行号机当时的源码位置，可能与优化后程序执行顺序不同。

## 依据与许可证

- 行号寄存器、特殊指令的地址/行推进、目录与文件描述符、终点状态取自 DWARF 5 标准第 6.2 节。[DWARF 5](https://dwarfstd.org/doc/DWARF5.pdf)
- 逐行核对采用 LLVM 的行表转储。独立工具能定位首次寄存器偏差。[llvm-dwarfdump](https://llvm.org/docs/CommandGuide/llvm-dwarfdump.html)
- 已链接样本的地址到文件与源码行对照采用 GNU 工具。[GNU addr2line](https://sourceware.org/binutils/docs/binutils/addr2line.html)

项目原创源码、测试、示例按 [MIT 许可证](LICENSE) 发布。验证工具由使用者自行安装，按各自上游许可证发行。
