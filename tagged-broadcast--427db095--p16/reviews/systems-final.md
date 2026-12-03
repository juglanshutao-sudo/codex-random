# P16 终审 · 零拍诊断和归档重查

2026-12-03 UTC，6447cb45e0a14f19d552b42b54f8b10301f0b49f，CPython 3.12.14。项目目录对提交 git diff 为空；临时副本内 26 个受控文件逐一匹配 Git blob 哈希。查阅新版 replay.py、audit.py、test_audit.py；审计器调用顺序解释器，逐条指令建立静态来源链，并据各时段独立核对归档中的调度，不调用 simulate。

| 独立命令与数据 | 实际结果 |
|---|---|
| 用首轮仅有 `.init R0 -8` 的程序运行 `replay.py empty.asm --cycle 1`，再用非空 same-register.asm 查询第 11 拍 | 前者退出 2，报 program executed zero cycles; no cycle to inspect；后者退出 2，实际范围为 1..10。首轮错误的 1..0 区间消失。 |
| `replay.py empty.asm --json` 后直接运行 `audit.py empty.json`；请求 --tag I1 | 正确保留 R0=−8，报告 audit OK、0 producers、0 cycles。不存在的 I1 退出 2，指出 unknown producer。 |
| 重建 same-register.json，和 V1 归档 cmp；`audit.py same.json --tag I2`；以 --mul 2 导出单总线 bus-duel 再查 I2 | V1 档逐字节一致。前者源 A 为 I1=6 在第 8 拍回写、源 B 为初值 4，等待数为 6、0、0。后者两值均来自初值，等待数为 0、0、1，对应额外争用的一拍。 |
| 用首轮自造的双旧写者程序重建单/双总线档，参数 --add 3 --mul 2，分别 audit --tag I3 | 两档均通过，分别 14、13 拍，终态 R4=15、R5=30。两源分别在第 6 或第 5 拍收到同一 I2=15。删除双总线档第 5 拍 I2 广播接收者列表末项，退出 2，定位 cycle 5.bus[1].woke，期望 3 项。 |

## 双候选仲裁反例

以单总线 bus-duel 的归档为本，把 I1 与 I2 的 write 时间从 4、5 交换为 5、4，同时调整第 4–5 拍的广播、剩余候选、保留站、所有者和寄存器，使归档后半段描述“年轻者先写”的同一过程。四个阶段仍各自按序，最终值和顺序基准均未改。单独运行 `python -B audit.py reordered.json` 退出 2，报告 `cycle 4.write arbitration[0]: expected 'I1', found 'I2'`，在仲裁处即定位错误。这个反例同时替换了观察字段，独立于仅改时戳的原测试。

`python -B -m unittest -v test_replay test_audit` 共 12 项通过。原诊断问题已关闭，旧档、空档、额外等待和双生产者竞争均按声明模型通过，修改接收者或同拍仲裁均被拒绝。结论限于检查档案内部一致性；同一套自洽记录的外部生成来源不在此格式的证明范围。无未闭项。
