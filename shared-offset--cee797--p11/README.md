# 共用游标

用一段 JSON 重放父子进程的文件操作，查出哪一步读取改变了另一处的偏移。每一行展示各个描述符绑定的打开文件描述（OFD）、当前位置，以及各自的 close-on-exec 标志。加上 `--kernel` 会在临时文件和真实进程上执行同一调度，逐步核对所有进程的读取、偏移和标志。

## 跑一遍

Python 3.9 或以上，仅依赖标准库。模型模式可单独使用。内核对照需要支持 `fork` 和 Unix 域套接字的 POSIX 环境。

```sh
python3 -B shared_offset.py examples/equal-offsets.json --probe-aliases
python3 -B shared_offset.py examples/family.json --kernel
python3 shared_offset.py examples/family.json --kernel --json
python3 shared_offset.py examples/disputed-offset.json --kernel
python3 -B verify.py
```

家庭调度中，第 6 步父进程从 `src` 读到 `61`（a）。第 7 步子进程从 `alias` 读到 `62`（b）。两者显示同一个 `d1`。第 8 步子进程从 `separate` 读到 `61`，因为它在第 4 步单独打开了文件。第 9 步只有子进程的 `alias` 带 `[C]`。第 17 步关闭最后一个 `d1` 引用后，JSON 的存活描述表中只剩 `d4`。

分歧调度演示一次真实的诊断。子进程读过 `00`，父进程却预期再次读到 `00`。程序以状态 1 退出，首处分歧在第 4 步，预期 `00`，实际 `ff`。完整报告中的内核读数也是 `ff`，随后偏移为 2。

## 偏移相同的两个 fd 是否共享游标

第一条命令在每个步骤后暂停调度，用真实 lseek 暂时移动一个 fd，逐进程读取所有 fd 的位置，以跟随变化的条目组成共享组。随后恢复原位置，再次读取所有偏移和标志，确认完整状态还原，才继续执行。每组只需探测一个代表。该功能仅在工具创建的私有进程、私有文件中运行。

在 [等偏移示例](examples/equal-offsets.json) 的第 4 步，六个父子描述符的位置和标志完全相同，探测实测出 4 个成员和 2 个成员的两组。第 5 步对子进程执行 dup2，将两组变为 3 + 3。第 7 步六个位置再次相同，内核仍能区分两组。第 9 步父进程读到 b，验证调度在探测后能继续运行。[全文本演示](evidence/v3-demo.txt) · [逐次移动和还原的原始读数](evidence/v3-equal-offsets.json)

使用 `--probe-aliases` 会自动启用内核对照。JSON 字段 `ofd_probe.groups` 是内核实测的共享组，每个成员为二元组 `[进程名, fd名]`；`experiments` 保存代表、标记位置，以及各 fd 移动前、移动中和恢复后的读数。若模型合并或拆开了实测组，差异位置为 `/ofd_groups`。一次对照试验故意把模型中的两个独立打开合并，两者偏移和 CLOEXEC 一致。普通核对得到 0 项差异，主动探测在第 2 步得到 1 项 OFD 分组差异。[受控反例](evidence/v3-sensitivity.json)

## 写自己的调度

```json
{
  "files": {"packet": {"hex": "00 ff 42"}},
  "steps": [
    {"op": "open", "fd": "input", "path": "packet", "cloexec": true},
    {"op": "fork", "child": "reader"},
    {"op": "read", "p": "reader", "fd": "input", "count": 2, "expect": {"hex": "00ff"}},
    {"op": "seek", "fd": "input", "whence": "CUR", "offset": 0, "expect": {"offset": 2}}
  ]
}
```

把 JSON 交给 `python3 shared_offset.py TRACE.json`，也可通过 `python3 shared_offset.py -` 从标准输入读取。所有层级的 JSON 键都必须唯一，出现重复键时会在执行前指出键名并退出。文件内容可写为 UTF-8 字符串或 `{"hex":"00 ff"}`。文件名是样本内的键，运行内核对照时程序只访问自己生成的数据文件。步骤按数组顺序执行，`p` 默认为 `parent`，新进程可以继续派生子进程。

| op | 所需字段 | 行为 |
| --- | --- | --- |
| open | fd, path | 把新打开的描述绑定到空闲逻辑名。可选布尔值 cloexec，默认 false。 |
| dup | fd, to | 新建别名，要求 to 空闲。新条目清除 CLOEXEC。 |
| dup2 | fd, to | 用来源替换 to。同一 fd 保留原有标志，无效来源保留现有目的绑定。 |
| fork | child | 子进程复制当前 fd 表，父子继续共享打开文件描述。 |
| read | fd, count | 最多读取 count 字节。结果 hex 为小写十六进制，offset 为读取后的绝对字节位置。 |
| seek | fd, whence, offset | 从 SET、CUR 或 END 移动有符号偏移，返回新的绝对位置。 |
| set_cloexec | fd, value | 布尔值 true 打开当前进程中该 fd 的 close-on-exec 标志。 |
| close | fd | 解除一个绑定，最后一个引用释放后从存活描述表中移除。 |

`fd`、`to`、`child` 都是非空字符串。逻辑名允许不同机器上的 fd 编号不同。对占用的名字执行 open / dup 会记录工具级 `SLOT_BUSY`。系统动作报错（如 `EBADF`、`ENOENT`、`EINVAL`）会作为步骤结果保留，后续步骤继续执行。可选 `expect` 比较结果中的 `hex`、`offset` 或 `error`。示例中的 `{"error":"EBADF"}` 可以把一次预期失败作为验收点。没有断言时，返回的系统错误本身不会使回放失败。

## 读报告

文本行 `alias=d1@2[C]` 表示别名指向第 1 步打开的描述，字节偏移为 2，且该 fd 已设置 CLOEXEC。JSON 每步保留以下字段。

- `result` 记录返回数据、绝对位置或错误名。
- `processes` 给出逐进程的 fd → OFD 绑定和 CLOEXEC。`descriptions` 给出所有存活 OFD 的文件、偏移和逻辑引用数。
- `kernel` 在对照模式下记录系统调用结果和每个描述符实测的偏移、CLOEXEC。模型中的 OFD 名和引用数来自绑定关系。普通内核对照检查读取的字节、偏移和标志，主动探测还会独立核实描述符分组。
- `differences` 把预期与模型的分歧记为 `expect`，把模型与内核可观测值的分歧记为 `kernel`。文本模式突出首处分歧，JSON 保留全部记录。

退出码 0 表示回放通过，1 表示存在分歧，2 表示输入或执行条件有误。对照使用一条指令、一次应答的屏障，保证每个步骤结束才执行下一步；由实际执行该步骤的进程调用 `os.open/dup/dup2/fork/lseek/read/close` 或读写继承标志。默认的 POSIX CLOEXEC 语义在 open 和 dup 时显式设置，避开 Python 默认不可继承的差异。

报告顶层的 `offset_domain` 定义绝对偏移域。内核对照会在同一临时目录用独立普通文件做二分 lseek 探测，记录最大可达位置、首个失败位置及 errno。累计位置越界时模型返回该宿主错误并保留原位，内核逐步独立执行原始 seek。此校准假定同目录普通文件共享单调的可达偏移上界。若探测到有符号 64 位最大位置也可达，`first_rejected` 为 null。纯模型模式采用有符号 64 位上限。每次 seek 的参数边界与绝对位置边界是两个不同的条件。

## 适用范围与复核

面向按指定顺序操作的可 seek、只读普通文件。支持 EOF、越过文件末尾的 seek、独立打开、替换和多代 fork。每次 read 最多 1 MiB，seek 的单次参数范围为 ±2⁴⁰ 字节。回放保留全部步骤快照，长调度的内存用量随步骤数和活动绑定数增长。主动探测每步需要对每一共享组扫描两次全部描述符，JSON 也保留每组的各 fd 读数。当前不执行 exec、写入、并发竞态、符号链接或真实程序的追踪，也不模拟其他 fd / 文件状态标志及资源耗尽。

| 材料 | 内容 |
| --- | --- |
| [原型与实测回执](evidence/kernel-pilot.json) | 六字节文件的七项系统调用测量，可用 `python3 kernel_pilot.py` 复跑。 |
| [家庭调度](examples/family.json) / [完整实测](evidence/v1-family.json) / [文本演示](evidence/v1-demo.txt) | 18 步，包含坏源、独立打开和最后一次关闭。 |
| [边界调度](examples/boundaries.json) / [完整实测](evidence/v1-boundaries.json) | 29 步，包含兄弟和孙进程、二进制内容、负 seek、别名覆盖、EOF 及错误后继续。 |
| [分歧调度](examples/disputed-offset.json) / [完整实测](evidence/v1-disputed-offset.json) | 4 步重现错误预期。 |
| [独审反例输入](examples/regressions/) / [V1 失败输出](evidence/v1-before-regressions.json) / [V2 修正后输出](evidence/v2-after-regressions.json) | 累积 16 次相对位移与重复键文件，分别通过文件和标准输入复现。 |
| [V3 实测](evidence/v3-equal-offsets.json) / [敏感性对照](evidence/v3-sensitivity.json) | 跨进程偏移脉冲实测，附错误合并模型的受控比较。 |
| [V1](evidence/v1-verify.txt) / [V2](evidence/v2-verify.txt) / [V3 测试记录](evidence/v3-verify.txt) / [迭代记录](ITERATIONS.md) | 命令行测试、两处独审问题的修复及逐轮变化。 |

## 来源与素材

操作序列、展示、实现和测试文件均为本项目原创，只使用 Python 标准库。技术依据如下，仓库没有复制外部手册的正文或图像。

- POSIX.1-2024 对 dup2 的覆盖、坏来源和同一 fd 分别给出了语义。[dup, dup2, dup3](https://pubs.opengroup.org/onlinepubs/9799919799/functions/dup.html)
- Linux open(2) 说明每次 open 建立新的打开文件描述，并在其中记录文件偏移。[open(2)](https://man7.org/linux/man-pages/man2/open.2.html)
- Linux fork(2) 说明父子对应描述符引用同一个打开文件描述，因而共享文件偏移。[fork(2)](https://man7.org/linux/man-pages/man2/fork.2.html)
