# Inode Ledger · 启动包硬链接清单

`bin/rescue-shell` 在包里占 0 字节，`bin/sh` 占 16 字节。它们共用同一设备及 inode。启动包维护者可以用 Inode Ledger 查出两个名字各自可见的文件长度、SHA-256 和供给字节的记录，随后核对另一段中重用同一 inode 的独立文件。

输入是一份未压缩的 SVR4 new ASCII CPIO（`070701` 或带加和校验的 `070702`）或这类段的拼接。输出是可读清单或 JSON。扫描器只读归档。每个 `TRAILER!!!` 结束当前段并清空链接关系。分组核对 `nlink` 和存在数据的成员，区分确实为空的共享文件、未完整收录的组和不同载荷副本。归档可以合法地只包含一个硬链接名字或依次覆盖内容，这两种情况属于需要维护者判断的审计发现。

## 验收与条件

- 使用独立实现 libarchive 写出的真实文件，验证最后一个名字携带数据时，先前名字的逻辑大小和散列也正确。
- 核对段边界、设备号、名称对齐、载荷对齐、空文件组和数据校验；格式错误须指出位置，调用方可修正输入后重试。
- 维护者能用退出码区分审计发现与读取错误，并可保存 JSON 再读取。需要 Python 3.10 或更新版本。归档大小和组数将影响内存，用规模实验记录实际边界。

项目负责人 `/root/p06`，批次 `20261202-ef739a`，槽位 P06。稳定目录沿用了登记前的命名，立项取舍、工作流依据和三项参照见[研究记录](RESEARCH.md)。

## 运行

```sh
python3 inode_ledger.py evidence/libarchive-rescue.cpio
python3 inode_ledger.py evidence/libarchive-rescue.cpio --json --strict > manifest.json
python3 -m json.tool manifest.json
python3 -B -m unittest -v
```

也可以提供标准输入，例如 `gzip -dc boot.cpio.gz | python3 inode_ledger.py -`。多种封装混排的整幅启动镜像需要先由外部工具拆分。这里接受原始 CPIO 记录流，同一流中允许多个 trailer 和空字节填充。名称按原始字节辨别，JSON 对非 UTF-8 字节使用 Python `surrogateescape` 映射。所有记录按归档顺序保留。此清单描述归档成员；目录覆盖、路径解析和运行时文件系统行为应另行核对。

`source` 是当前段内从 1 开始的成员索引。`stored_size` 是该条记录的实际长度，`logical_size` 与 `sha256` 描述组的最终载荷。普通空文件的 SHA-256 是空串散列；完整的全零字节组没有供给载荷的记录。缺员且没有任何数据时，逻辑长度和散列均为 `null`，调用方可以据此保留不确定性。设备节点保留 `rdev`，目录的 `nlink` 不参与文件硬链接分组。

默认成功解析即退出 0。`--strict` 对完整清单中的审计发现返回 1。读取失败或归档损坏返回 2，错误在标准错误输出并附可定位的字节偏移。示例有[真实文本输出](evidence/demo.txt)和[保存的 JSON 清单](evidence/demo.json)。

## 研发记录

| 阶段 | 实际工作与证据 |
| --- | --- |
| V0 | 使用本机 libarchive 3.7.4 写入两个同 inode 的名字，原始头的偏移为 0、128，264 处为 trailer。[生成器](evidence/probe.py)可以在装有 libarchive 的机器上通过 `python3 evidence/probe.py sample.cpio` 复现。[原始记录](evidence/v0.txt) |
| V1 | 实现 newc/CRC 逐条扫描、分段、来源回填、异常发现与 CLI。对独立样本、设备/段边界、载荷覆盖、CRC、名称补零、空与缺员组、错误退出进行真实子进程验收。[测试原始输出](evidence/v1-tests.txt) |

V2 根据独立评审的两种输入做了修正。同组同类型的硬链接设备记录若指向不同设备号，清单保留两个原值并发出 rdev-conflict，严格模式返回 1。含内嵌 NUL 的符号链接目标附原始记录偏移报错，返回 2。新增测试同时覆盖合法的同设备别名。修正前有两项测试失败，修正后八项通过。[独立评审](../_lab/batches/20261202-ef739a/reviews/P06/p08.md) · [测试记录](evidence/v2-tests.txt)

### 分段读取

对由多个独立归档拼接而成的镜像，可以运行 `python3 inode_ledger.py image.cpio --segments-jsonl`。每遇到 trailer 就解析该段的硬链接，输出一行包含完整段和本段发现的 JSON。成功读完才会输出 kind 为 complete 的末行。下游应检查退出状态及末行；如果后段损坏，已输出的前段仍可审阅，整幅镜像尚未通过。单段特别大的镜像仍需保存该段成员。

V3 将跨段保留的清单拆成生成器，原有文本和完整 JSON 接口均复用相同解析结果。复现峰值分配实验可运行 `python3 -B evidence/segment_memory.py`。输入缓冲在追踪开始前已构造，实验测量 Python 分配，不代表进程总内存。在相同单段样本上从 8 增至 512 段，分段方法的峰值基本稳定。[实测字节数](evidence/v3-memory.txt) · [流式结果、错误末段和常规回归](evidence/v3-tests.txt)
