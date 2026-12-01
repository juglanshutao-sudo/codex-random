# 条带复原 · Stripe Salvage

把一个文件拆成 `k` 个数据分片和 `m` 个校验分片，任意保留 `k` 个完好的分片即可还原原文件，也可以重建整套分片。适合存储课程实验，也可在有限内存下处理大于内存预算的普通文件。输入是普通文件，输出是可打开的普通文件、分片目录和可保存的 JSON 校验凭证。

## 运行一次恢复实验

在本项目目录执行。依赖为 Python 3.9+ 标准库和提供 `renameat2(RENAME_NOREPLACE)`、硬链接的 Linux 本地文件系统。示例使用临时目录，自动核对恢复文件及重建分片的每一个字节。

```sh
python3 examples/demo.py
python3 -m unittest -v
python3 probe.py
```

自己保留一次实验结果可运行以下命令。选择尚不存在的输出路径，父目录须存在。删除与改写仅针对本次新生成的分片。

```sh
python3 salvage.py encode examples/field-notes.txt my-set -k 3 -m 2
rm my-set/shard-000.bin
printf X > my-set/shard-004.bin
python3 salvage.py inspect my-set
python3 salvage.py recover my-set field-notes.recovered.txt > receipt.json
cmp examples/field-notes.txt field-notes.recovered.txt
python3 salvage.py repair my-set complete-set
python3 salvage.py inspect complete-set
```

`inspect` 列出零起始的 `missing`、`corrupt`、`valid`、`unreadable` 和按数量判断的 `recoverable_by_count`。即使损坏超过容量，完成检查仍返回 0。恢复或修复必须通过完整码字、原始 SHA-256 和尾部填充验证。成功返回 0 并输出 JSON，`basis` 是解码所用的实际分片序号。错误返回 2，诊断写入 stderr。完整运行记录见[示例输出](evidence/v3-demo.txt)。

## 格式与正确性

- 序号 `0..k-1` 保存连续的原始字节。令 `w=ceil(length/k)`，每份长度为 `w`，末尾补零。空输入生成 `k+m` 个零长度分片。恢复按清单中的 `length` 裁切，原文件末尾真实的 NUL 字节会保留。
- 每个字节位置是 GF(2⁸) 上独立的一个次数小于 `k` 的多项式。不可约多项式为 `x⁸+x⁴+x³+x²+1`（0x11d），生成元为 2，域元素按多项式低位系数编码。分片序号就是求值点，含零，故 `k≥1, m≥1, k+m≤256`。任意 `k` 个不同点唯一确定多项式。系统型行在数据点保留原值，其他行用拉格朗日插值求值。
- `manifest.json` 声明格式/编码、数据与校验数量、原始与分片长度、原文件及每个分片的 SHA-256。`manifest_sha256` 校验移除此字段后、按键排序且使用紧凑分隔符的 ASCII JSON。清单中没有自由文件名，成员固定为 `shard-NNN.bin`。打开前先检查清单字段、长度关系、摘要格式及清单自身校验。请另存清单或保留编码时输出的摘要凭证；清单意外丢失后，CLI 无法自动辨认一套无头分片。
- 编码和修复先在目标同级写临时目录再原子发布。恢复文件先在目标同级写完并刷新，再以硬链接原子发布。并行竞争同一个目标时仅一个成功。源文件、受损分片目录和已存在的目标均可保留供复查。此保证针对运行中的失败与路径竞争，断电持久性取决于文件系统。

## 目标、依据及参照

**可核实的工作流。** Backblaze 公开说明其 Vault 使用 17 份数据和 3 份校验，分散保存，丢失部分分片时执行恢复。课程使用本地目录演示这项机制。学习者希望看到损坏分类和解码依据是本项目的教学设计假设，当前没有学生访谈数据。[Backblaze 的公开实现说明](https://www.backblaze.com/blog/reed-solomon/)

| 参照 | 观察到的做法 | 本项目的取舍和检验 |
| --- | --- | --- |
| [Backblaze Reed–Solomon](https://www.backblaze.com/blog/reed-solomon/) | 系统型数据和冗余校验，披露了不同实现的吞吐测量 | 公开字段多项式与解码基底索引，用独立长乘法判据检查所选分片的组合 |
| [Ceph erasure coding architecture](https://docs.ceph.com/en/latest/architecture/erasure-coding/) | 用 ABC/DEF/GHI 展示切块和缺数据时如何从剩余块解码 | 固定三个连续数据分片的简单示例，再测试数据和校验混合丢失；目录模拟分片位置 |
| [Parchive par2cmdline](https://github.com/Parchive/par2cmdline) | 将创建、验证、修复划成可独立执行的命令，报告损坏 | 独立检查分片，再将修复结果写入新目录；查看凭证后可复核旧分片 |

## 实验与边界

关键难点在于对任意幸存集合选择正确解码行、分清有效零字节与填充、在完整性失败时保全证据。V0 至 V3 的改变、验收和后续方向见[迭代记录](ITERATIONS.md)。本格式每套包含一个对象。编码、检查、恢复与修复都按块处理。以至多 1 MiB 的输入基底块计算，Python 解释器、哈希表、文件缓冲和运算临时对象另占内存。恢复临时空间约为原文件大小；整套修复约为分片总大小。修复最多同时使用 k 个输入和 k+m 个输出文件描述符，大配置需要相应的文件描述符限额。分片中一个字节损坏即将整份标为擦除。摘要只能发现内容差异，无法证明清单来自可信作者。分散故障域和认证清单由使用者安排。

`field.py` 提供有限域运算，`salvage.py` 提供命令与格式验证，`probe.py` 为独立判据，`test_salvage.py` 和 `examples/` 覆盖命令行工作流。`examples/field-notes.txt` 是本项目原创虚构地层记录，示例数据以 CC0-1.0 公开。项目维护槽位为 P13。


## 流式性能与历史兼容

```sh
python3 -B stream_bench.py --mib 32 --cap-mib 48
python3 -B stream_bench.py --mib 64 --cap-mib 48
```

测量条件为 Linux x86-64、Python 3.12.14、4 个数据片及 2 个校验片。在确定性二进制文件末尾增加五个字节，删除数据片 0 并翻转校验片 5 的最后一字节。每条命令以独立子进程运行。采集 Linux wait4 的 ru_maxrss（KiB）与墙钟时间，最后逐字节比较载荷并重新散列所有修复分片。48 MiB 是各子进程的地址空间限额。

| 载荷及实现 | 编码 RSS | 检查 RSS | 恢复 RSS | 修复 RSS |
| --- | ---: | ---: | ---: | ---: |
| 32 MiB + 5 B，V2 | 128736 KiB | 52864 KiB | 134848 KiB | 135016 KiB |
| 32 MiB + 5 B，V3 | 13344 KiB | 12288 KiB | 13348 KiB | 13348 KiB |
| 64 MiB + 5 B，V3 | 13344 KiB | 12288 KiB | 13320 KiB | 13348 KiB |

三行是同一环境各运行一次的记录。V2 测量未加限额；另用 48 MiB 限额时，它在读取 32 MiB 输入的编码阶段触发 MemoryError。流式版的两次运行均在限额内完成。[V2 原始测量](evidence/v2-baseline.json) · [V3 32 MiB](evidence/v3-32mib.json) · [V3 64 MiB](evidence/v3-64mib.json)

新读写器沿用 V1 的字节布局与 JSON。单元测试含由 V1 生成的固定历史向量。若另有历史代码，运行 `python3 verify_compat.py /path/to/old/salvage.py`，旧文件同目录应带有其 `field.py`。已用 V1 冻结版本 f7cb96a500 分别编码给对方读取，覆盖空文件、跨块、五份数据片全失与总共 256 片的配置。[兼容复验](evidence/v3-interop.txt)

[独立评审、修正情况与最终复验](docs/review.md)
