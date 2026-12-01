# 迟到事件工坊 · Watermark Works

给流式系统学习者的单分区事件时间实验台。通过一个可编辑的 JSONL 闸机日志观察同一窗口按水位首次出数、补数订正和超期旁路，保存断点后可在新进程中继续。只需 Python 3.10+ 标准库。

在本项目目录执行：

```sh
python3 -B works.py examples/turnstiles.jsonl
python3 -B oracle.py examples/turnstiles.jsonl
d=$(mktemp -d)
python3 -B works.py examples/turnstiles.jsonl --through 4 --save "$d/state.json" > "$d/first"
python3 -B works.py examples/turnstiles.jsonl --resume "$d/state.json" > "$d/rest"
cat "$d/first" "$d/rest" | cmp - evidence/v0-oracle.jsonl
```

日志每行一条操作。可复制样例后追加事件或水位，使用 `--width 10 --grace 5` 配置一轮新实验。窗口按 0 对齐，左闭右开，时间和值为整数。水位只前进或停留。对窗口末端 E，水位到达 E 时输出当前累计值，随后每条获准补数立即更新。水位到达 E+grace 后该窗退出，后续输入原值进入带 `kind=late` 的逻辑旁路。相同水位不会重复发射。跨越多个边界时按起点、键的 Unicode 顺序发射已建窗口。文件结束不会推进水位。

输出中的 `at` 是触发输入行号，`revision` 从 1 开始。以 `(key,start)` 为键覆盖旧记录，同窗多条 pane 的 total 不能相加。首次在容忍区内出现的键立即发出 `phase=late_update,revision=1`。样例 east 在第 4 行给出 7，第 5 行订正为 9，第 8 行的负调整订正为 8，第 10 行则因水位等于截止值 15 被旁路。第 12 行跨越两个边界，仍会输出 west 的累计值 7。输入和值为原创教学样本。

## 可安全重试的输出与断点

`--save` 适合在终端观察实时输出。遇到坏行时它退出 2，旧断点继续有效，但先前写入 stdout 的结果可能已被下游读到。自动任务可使用 `--bundle 新目录` 将本段输出和断点同时发布。目录的父目录须已存在。一次调用成功后才消费该目录，失败时修正未消费的日志后缀并用同名目录重试。程序拒绝覆盖已成功发布的目录。

```sh
d=$(mktemp -d)
python3 -B works.py examples/turnstiles.jsonl --through 4 --bundle "$d/first"
python3 -B works.py examples/turnstiles.jsonl --resume "$d/first/state.json" --bundle "$d/rest"
cat "$d/first/output.jsonl" "$d/rest/output.jsonl" | cmp - evidence/v0-oracle.jsonl
```

`--through` 为从 1 开始的绝对输入记录数，0 可用于初始断点。恢复会校验快照校验和，并重新读取已消费字节校验日志前缀，因此要求该段日志包括换行保持相同。后缀可追加或更正。断点以同目录临时文件及替换写入，bundle 以同文件系统的目录改名发布。覆盖式聚合结果可用 (key,start,revision) 做幂等键，旁路可用日志标识加输入行号去重。并发多分区、外部数据库的事务提交和机器断电后的文件系统持久性不在本实验的保证范围。

```sh
python3 -B -m unittest -v
```

## 该改哪一行

要研究“迟到”的含义，可以复制样例把第 9 行水位 15 改为 14，再运行引擎。此时第 10 条 east 事件仍在宽限期内，会发出第 4 版累计值 16。使用 `--grace 0` 时，east 在第 4 条水位后退出，后续 east 补数全部进旁路。键由非空字符串标识，输入里的布尔值、浮点数、重复字段、未知字段、回退水位均会报错。同一内容的两条事件代表两次观测。单个输入日志里 `at` 与键窗组合可定位每条输出。

|文件|用途|
|---|---|
|[闸机日志](examples/turnstiles.jsonl)|12 条原创合成记录，单位为任意统一整数刻度，value 为该闸口的净增计数|
|[在线算子](engine.py) / [命令行客户端](works.py)|按到达顺序处理、自定义窗口与宽限、分段发布及恢复|
|[离线 oracle](oracle.py) / [共享语法](records.py)|批量重建预期结果，单独执行；与算子共用输入校验|
|[原始结果](evidence/v0-oracle.jsonl) / [第 4 行快照](evidence/at-record-4.json)|供逐行比对的样本，已有样本快照可直接用于 `--resume`|
|[研发记录](evidence/stages.md) / [工作流参照](evidence/references.md)|技术假设、原始实验、独立反馈、实测开销与边界|
|[测试](test_works.py) / [基准脚本](evidence/benchmark.py)|48 条固定种子轨迹逐断点验证，每次运行覆盖 2,208 种恢复点|

工程负责人为批次 P11。实现使用 CPython 标准库、unittest、临时目录与本地文件系统，验证环境为 Linux / CPython 3.12.14。示例、代码和基准脚本均为本项目原创。参考文档仅链接说明语义取舍，未引入第三方代码、数据或素材。
