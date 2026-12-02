# Journal Kiln · 事务日志实验台

向一个普通文件提交键值批次，再截掉提交标记的最后一个字节。重新打开时，上一批的库存完整可见，本批的修改和删除一起消失。每次检查会列出已经提交的字节边界。教学用命令行工具，Python 3.10+ 标准库，要求支持 flock、原子替换和目录 fsync 的本地 Linux 文件系统。

## 用一分钟做一次恢复

在项目目录运行。演示使用新建的临时目录，每一步通过新的 CLI 进程执行。

```sh
python3 -B demo.py
```

第二个批次在第 201 字节结束。演示只保留 200 字节，此时可见的提交边界是 87。显式修复剪掉最后 113 字节；重新提交再压缩，得到 98 字节的文件，键 clay 的值为 30 kg。完整输出见 [demo.txt](evidence/demo.txt)。

保留一份自己的库存，使用可写目录中的新路径。一个 JSON 文件对应一次提交；数组按给定顺序执行。键是非空 Unicode 文本，值是 Unicode 文本，删除缺失键没有副作用。每批规范化后的 UTF-8 JSON 最多 1 MiB。

```sh
python3 -B kiln.py append inventory.jk examples/receive.json
python3 -B kiln.py append inventory.jk examples/fire.json
python3 -B kiln.py inspect inventory.jk
python3 -B kiln.py compact inventory.jk
python3 -B kiln.py inspect inventory.jk
```

从标准输入写入可用 `python3 -B kiln.py append inventory.jk -`。检查只读日志内容，会在目录中打开持久锁文件。退出码 0 表示成功，2 表示参数、输入、I/O 或写入前置条件错误。inspect 遇到不完整尾部返回 3，结构/校验损坏返回 4，两个结果均带已验证前缀快照。fault_at 指向第一个无法验证的区域（帧头、负载或提交标记）的起点，valid_end 是可见提交的文件偏移上界。修复仅对有证据支持的追加中断使用 `python3 -B kiln.py repair inventory.jk`。损坏时所有更改命令拒绝操作；没有自动跳过坏事务的接口。

## 如何核对

```sh
python3 -B -m unittest discover -v
python3 -B campaign.py
python3 -B crash_windows.py
python3 -B bench.py
```

- 单元与进程测试除了覆盖成功路径，还创建截断的提交标记、中间损坏、超一帧快照和原子替换失败。四个进程各自写入 12 个独立键并穿插压缩，最后由全新 CLI 进程检查全部 48 个值。
- 故障注入独立从文件大小读取提交位置，使用三个手写的期望键值快照。对 302 字节样本枚举全部 303 个截断位置，再分别反转每个位置的 8 个比特。每次独立打开文件，检查返回状态、最后一个有效位置和完整可见状态。[运行结果](evidence/campaign.json)
- 真实进程终止实验分别在追加和压缩的 9 个边界用 SIGKILL 终止子进程，每次通过新的 CLI 进程检查快照、获取锁并追加。半个负载只暴露此前的 146 字节，压缩替换前后分别出现两个提交和一个提交，快照内容相同。进程被终止后，操作系统及文件缓存仍在运行。[九个观测点](evidence/crash-windows.json)
- 对不完整负载，读端逐字节检查合法操作、UTF-8、转义和剩余的精确长度。若仅缺 1 至 4 字节，还会从 CRC-32 反推唯一可能的后缀，再检查其语法。仅对已知追加中断执行修复。[判定范围](docs/format.md)
- 基准在新临时文件中顺序提交 100 批，每批更新 8 个键，循环使用 37 个键。每次完整验证当前文件并 fsync，重复 5 次。该云 Linux 实测中位数为追加 260.010 ms，压缩 5.459 ms。压缩从 26,200 字节到 1,067 字节，重放从 2.292 ms 到 0.181 ms。每个计时样本都核对压缩前后快照。数据在临时目录，读缓存和文件系统会影响复测。[原始五轮记录](evidence/benchmark.json)

## 为什么做这个练习

TinyKV 的公开课程直接要求实现字符串键值的批量修改和快照读取；SQLite 的公开测试方法直接记录了故障后检查事务全成或全败的实践。由此推断，可以让系统学习者用几十至几百字节的文件观察相同的问题。没有采集本工具的用户访谈或采用率数据。[TinyKV 课程作业](https://github.com/talent-plan/tinykv/blob/course/doc/project1-StandaloneKV.md) · [SQLite crash testing](https://www.sqlite.org/testing.html#crash_testing)

实现和练习数据均为本项目原创，仓库中没有收录第三方实现或第三方数据。参考文献只通过链接引用。有关格式、故障模型、并发适用条件和参照差距，请读 [协议与参照](docs/format.md)。[阶段记录](docs/stages.md)

[独立评审、问题与复验](docs/reviews/README.md)
