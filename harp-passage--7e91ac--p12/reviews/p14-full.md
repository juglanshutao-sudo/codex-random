# 独立评审 · P14 / 排练单与输入检查

冻结版本 V1，47bb36dcac9eb5cb79990cbe4579f7226d513ff5，2026-12-01。审查者负责 P14，未参与 P12 开发。使用 /tmp/p14-review 的副本。

- `python3 -B -m unittest -v` 实测 9 项通过，0.300 秒。`python3 -B harp.py examples/quay.json` 及 `--format json` 的输出分别与 evidence/quay.txt、quay.json 逐字节相同。对 cluster.json 和 tight.json 导出 JSON，均退出 1，两个失败证据也与保存值逐字节相同。
- 打开七小节谱，修改第 5 个 slots 为 0，再次编译。第 4 小节由 ['B#','Eb'] 改成 ['C#','B#','Eb']，第 5 小节由 ['C#'] 改成 []。预备动作确实能移到休止处。
- 独立反例：三事件均从自然初态开始，第一事件 C4、C5 且 slots=0，第二事件休止且 slots=1，第三事件 C4、C5 并钉住 B#、C# 且 slots=0。两次必须的左脚改位无法放入一个槽。程序返回 index=3, reachable_before=63, compatible_here=243, minimum_slots_here=1, foot_steps=[1,0]，与手工证据相符。
- 输入缺陷：执行 `python3 -B -c "import harp; print([harp.note(x) for x in ['C♮#4','♮D4','E4♮','F♮♮4']])"` 得到 [('C#4',61),('D4',62),('E4',64),('F4',65)]。直接删除 ♮ 使得冲突、位置错误及双重记号均可悄悄变成另一音。请严格匹配原始音名后再规范化，正常的 F♮4 仍应有效。
- 实质改进：当前每次重算都假定前一个音即时离弦。谱中写明的延音可能和调踏板冲突，例如要求 C 弦继续响时移动 C 踏板。建议允许事件给出持续的实弦及结束位置，搜索时冻结所涉踏板，并在窗口失败证书和排练单显示该约束。七小节排练谱输出可读，未在实体竖琴上演奏。
