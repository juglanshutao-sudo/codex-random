# 写缓冲显微镜

同一个四指令程序，两个线程是否都能读到旧值？用这个离线 CLI 列出顺序一致（SC）和带核内 FIFO 写缓冲（TSO）的寄存器结果，再逐步验证某个结果如何发生。适合已了解线程和共享内存、正在学习内存序的读者。

## 五分钟实验

在本目录使用 Python 3.9 或更高版本，只需标准库。

```sh
python litmus.py compare examples/sb.json
python litmus.py witness examples/sb.json TSO --pick '{"T0.rax":0,"T1.rax":0}' > /tmp/sb-witness.json
python litmus.py replay /tmp/sb-witness.json
python litmus.py compare examples/sb-one-fence.json
python litmus.py compare examples/sb-fenced.json
python -m unittest -v
```

在已运行的 [六步见证](demo/replay.txt) 中，第 2 步 T0 读到尚未更新的 y。第 5 步 T1 读 x 时，T0 的写仍在自己的 FIFO 中。最后的冲刷使共享内存均为 1，而两枚寄存器都保留了 0。原程序在 SC 有 3 种结果，在 TSO 有 4 种。只在 T0 的读写之间加完整栅栏，TSO 仍有 4 种。两侧都加后，00 从可达集合消失。[原程序](demo/sb.txt) · [单侧](demo/sb-one-fence.txt) · [双侧](demo/sb-fenced.txt)

## 写自己的程序

JSON 对象的 `memory` 给出所有地址的整数初值，`threads` 数组依次列出每个线程的指令数组。标识符由 ASCII 字母、数字和下划线组成，首位为字母或下划线。地址必须先声明。读寄存器是线程私有的，输出中的 `T0.rax` 表示线程 0 的 rax。重复写一个寄存器将覆盖上一次读值。

| 指令 | 作用 |
|---|---|
| `["write","x",7]` | SC 直接发布到共享内存，TSO 入本线程队尾 |
| `["read","x","r"]` | 优先读取本线程队列中最近的 x，否则读取共享内存 |
| `["fence"]` | 等待本线程队列排空后前进 |

各线程按给定指令顺序前进，内核可独立发布队首。完成执行要求所有指令执行且缓冲已空。模型只含普通、对齐、等宽的抽象字读写及完整栅栏。整数用作数据标签。未模拟缓存延迟、真实芯片、语言层数据竞争、分支、原子读改写或混合宽度。

`compare --json` 提供结构化输出。每种模型默认最多保存 50,000 个不同状态，可在程序路径后传 `--limit 500`。输出 `truncated` 时，已找到的结果均有执行路径，未观察结果仍未知。精确到边界但状态空间已耗尽时显示 `exhaustive`。[截断示例](demo/truncated.txt)

`witness` 的 `--pick` 指定全部最终寄存器。没有读取时使用 `'{}'`。JSON 凭据内含程序、模型、结果和每一步所选线程及动作，可带到另一台有本工具的机器重放。`replay --json` 输出每步的 PC、FIFO、内存和寄存器。非法动作、未排空及结果不符均报错退出。凭据验证其内含程序的一条合法执行；文件没有数字签名。

## 如何验证

广度优先遍历按完整状态去重，首个完成状态保留到该寄存器结果的最短路径。步长 1 指一次发射或一次队首冲刷。对这里的直线程序，每条完整执行在给定模型中步数相同；路径可区别在于事件顺序。没有分支意味着相当小的程序仍可能产生大量交错。总数是不同寄存器结果数量，并非概率或机器测量。

- [独立四事件实验](evidence/v0_oracle.py) 枚举 24 种写发布和读发生顺序，施加对应栅栏约束，可以单独运行 `python evidence/v0_oracle.py`。
- [八个测试](test_litmus.py) 覆盖消息传递、最新匹配写转发、FIFO 发布、栅栏仅等待本核、截断、篡改见证和 CLI。[实跑记录](evidence/v1-tests.txt)
- [输入出处与参照](evidence/research.md) · [版本与门槛](evidence/stages.md) · [独立评审入口](reviews/)

## 最少需要几处栅栏

给定一个希望排除的 TSO 最终结果，按新增栅栏数量由少到多枚举。位置 `[0,1]` 表示在原始线程 T0 已执行第 1 条指令之后插入完整栅栏。搜索包含各线程全部内部间隙，跳过紧邻已有 fence 的位置。线程开始时写缓冲为空，结尾的额外栅栏只影响排空时间，均无法改变此模型的最终寄存器集合。

```sh
python litmus.py fences examples/sb.json --pick '{"T0.rax":0,"T1.rax":0}'
python litmus.py fences examples/sb.json --pick '{"T0.rax":0,"T1.rax":0}' --json > /tmp/sb-fences.json
python litmus.py replay /tmp/sb-fences.json --trial 1
```

原程序只有两个位置。两种单侧插法均保留 00，各自有可重放反例。两处都插后，完整搜索的 31 个状态均没有 00，故最少需两处。报告以原始文档、位置列表及反例凭据记录每个试验。`--trial` 使用从 0 开始的编号，回放会核对目标、程序、所加栅栏和每个动作。[完整报告](demo/fences.json) · [单侧栅栏反例逐步记录](demo/single-fence-replay.txt)

每个方案最多探索 `--limit` 个状态，最多测试 `--max-trials` 个放置方案（默认 64）。有见证即证明该方案仍容许目标。确认排除必须穷尽此方案的状态空间。确认最少数量还要求更小的每一个方案均有存活反例；同等数量的其他位置可能尚未全部核实，详见 `all_minimum_placements_known`。若所有方案都产生存活反例，报告 `no-solution`。设置 `--limit 31` 后仍能证明双侧可排除 00，但三个更小方案均是未知，故最低数量留空。[预算边界](demo/fences-limited.txt)

输入文件、查询和凭据各层的键必须唯一。含重复地址、寄存器或模型字段的输入会显示冲突的键并以状态 2 退出。[评审原始反例](reviews/independent-v1.md) · [修复验证](evidence/v2-after.txt) · [最终测试记录](evidence/v3-tests.txt)

[独立终验与受审提交](reviews/accepted.md)
