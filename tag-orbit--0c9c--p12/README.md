# Tag Orbit · 循环标记系统实验台

先预测这个程序会走多久。输入队列为 `1`，第 0 条规则追加 `1`，第 1 条规则追加空串。单看队列，第一步和起点相同。走到第二步，你会看到空队列。要证明循环，必须让循环指针和队列同时重合。

## 打开实验台

需要 Python 3.10 或更新版本，仅使用标准库。在本目录运行以下命令。

```sh
python3 tag.py walk examples/phase-trap.json
```

按回车或输入 `next` 前进一步，用 `back` 后退，`go 0` 回到起点，`quit` 退出。每行左侧是当前步号、下一条规则序号和完整队列（超过 64 位显示首尾和长度）；右侧预告这一步要删除的队首、对应规则以及实际追加串。ε 表示空串。时间 t 对应执行 t 次转移后的状态。

```sh
python3 tag.py trace examples/woods-neary.json --steps 4
python3 tag.py trace examples/mathworld.json --steps 8 --start 2 --count 4
python3 tag.py run examples/repeat.json > my-cert.json
python3 check.py my-cert.json
python3 -B -m unittest -v
```

自定义输入文件恰有 `initial` 和 `program` 两个字段，例见 [持续增长案例](examples/growth.json)。队首为 0 时只删除，队首为 1 时删除并在队尾拼接当前规则的二进制串，两种情况下指针都循环右移。空规则合法，程序至少有一条规则，起始指针为 0。

## 证书能说明什么

| outcome | 含义 | 随附例子 |
|---|---|---|
| halt | 第一次到达空队列 | [相同队列、不同指针](examples/phase-trap.cert.json) |
| repeat | 当前完整非空状态与 repeat_from 步精确相等，后续必然周期重复 | [三个相同规则仍有三个指针位置](examples/repeat.cert.json) |
| step_limit | 已执行规定步数，停机和周期性仍未知 | [四步文献轨迹](examples/paper.trace) |
| cell_limit | 下一步会超过队列位数上限，保留最后一个界内状态，结论未知 | [每步净增一位](examples/growth.cert.json) |

默认最多执行 4096 步、保留 8192 位队列；用 `--steps N --cells N` 调整。上限为 1,000,000 步、262,144 位，最多 4096 条规则，规则总位数至多 262,144。初态超出队列预算会直接报错。证书保存完整输入、双预算、实际步数、判定、终态、重复见证的位置。检验证书运行 `python3 check.py FILE`，成功退出码 0，格式或语义错误为 2。

每步优先判断空队列，再比较一次布伦特检查点，随后判断步数预算和下一步长度。检查点依次为 0、1、3、7、15……；完整状态比对无需哈希，只常驻一个历史队列与一个活动队列；位数随队列预算受限。两次相同状态可能先于布伦特命中，因此有限预算内的未知结论仍可能包含重复。检测到的早期见证端点也可能晚于真正的周期入口。

`check.py` 独立从头执行另一套转移逻辑，在每个边界复核停用原因，比较证书的完整终态；与模拟器共享 JSON 输入规范。它验证证书所含机器，若要认定某个指定实验，还应核对证书内的机器和预算。输出适合交流和审计，无签名或来源认证。

[设计与参照](DESIGN.md) · [V0 测试原始结果](evidence/v0.txt)

## 回看长队列

```sh
python3 tag.py trace examples/middle.json --steps 3 --bits 35 10
python3 tag.py walk examples/growth.json --steps 24000 --cells 24001
```

第一条命令逐行展开从下标 35 开始的最多 10 位；中间的 `101` 随每个队首零被弹出而左移。[实际轨迹](examples/middle.trace)

第二条命令启动后输入 `go 24000`、`back`、`bits 23993 8`。最后一条从指定的零基下标读取至多 8 位，自动截在队尾；每次可查看 1–256 位。任何回看都保留真实的规则指针，终点行单独解释停机、重复或预算耗尽。达预算时不会显示未执行的追加操作。

交互游标每次前进只记被弹出的位。后退时从步号还原刚才指针，若被弹出的位为 1，先从队尾撤销该规则追加的字数，再把旧位放回队首。回看模式的历史容量为 ⌈已证实的步数 / 8⌉ 字节，至多 125,000 字节；活动队列另计。一次倒退的工作量只随撤销的追加长度变化。比较同一 24,000 步轨迹的 20 次相邻回退，见 [V2](evidence/v2-rewind.txt) 和 [V3](evidence/v3-rewind.txt)。运行 `python3 -B evidence/measure_rewind.py` 可在本机复测。

[完整阶段记录](evidence/stages.md) · [独立评审记录](reviews/acceptance.md)
