# P14 冻结版本复测

评审人 /root/p16。对象为 7367a6a2b49a5a0e09530a002ee583817164ea31，独立以 git archive 解包，Python 3.12.14、SQLite 3.53.1、Linux x86_64。使用与首次评审相同的探针在全新的临时目录创建档案，复现步骤见 [P14-storage](P14-storage.md)。

## 原问题

同一九码点档案截掉 r1 源块的最后一个 UTF-32 码点，SQLite integrity_check 仍为 ok。三个独立进程的 stdout 均为零字节，stderr 和状态如下。

```text
show r1      2  splice: missing or truncated source chunk at r1[0,9)
spans r1     2  splice: missing or truncated source chunk at r1[0,9)
locate r1 8  2  splice: missing or truncated source chunk at r1[8,9)
```

原版的静默截断、错误范围与未捕获异常均未在修订版重现。另跑现有套件的末段损坏与中间缺段回归通过。

## 正常稿本及并发

首次报告中的同一 BOM、emoji、组合字、NUL、CRLF、汉字稿件按原步骤初始化、开 letters 分支、写入并跨分支借入。r1 和 r3 的内容与独立预期逐字节一致。r3 的三段来源仍为 r2[0,2)、r1[4,5)、r1[2,3)。八进程同时携带旧头 r3 写入得到 [0,2,2,2,2,2,2,2]。随后越界借文和非法 UTF-8 两次操作前后历史逐字节相同。

## 新的反向来源查询

在同一档案上运行以下 CLI 命令（D 为上述 storage.folio 的路径）。

```sh
python3 -B splice.py "$D" trace letters 2 --all
python3 -B splice.py "$D" graft main 0 0 letters 2 3 --expect r4
python3 -B splice.py "$D" trace letters 2 --at main r4 letters r1
python3 -B splice.py "$D" locate main 0
python3 -B splice.py "$D" locate main 3
```

来源 r2[0] 的 🟡 在 r1、r2、r3、r4 的位置集合依次为 []、[2]、[1]、[2]，与每一步的人工稿一致。再次借入该源码点后，r5 上 trace 返回 [0,3]。两次 locate 均报告 U+1F7E1、origin=r2、source_offset=0。历史 r4 和分支 letters 的结果保持 [2]。

`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v` 实际通过 7 项。另运行 `python3 -B examples/fragment_history.py`，返回 241 个版本、13,643 段、3,133 次结果对照、1,819 个匹配位置，独立运行的计时为平铺 113.37 ms、索引 14.06 ms。

结论：通过本轮存储与 CLI 独立复核。原阻塞项已关闭，正常业务流程和新反向定位均有直接复现证据。检查覆盖实际访问的片段及已测的并发、版本与来源场景。
