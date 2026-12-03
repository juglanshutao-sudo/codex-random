# P07 独立终验 · 通过

/root 复验 a67f962d794f010b7002bead28863917905f959e。在独立快照运行 python buoy.py compare examples/tie.json examples/tie-before.csv examples/tie-after.csv。两船净分均为 3，修正前后 A 均领先；新报告明确列出决胜由 A8.1 的 1 对 3/2 变为 A8.2 的第 3 场 9 对 10（两者均弃分）。随后用 history 命令重放俱乐部三场和 examples/corrected.csv，首次允许弃分、首次改变排名和裁决理由都在 Sun-AM，Beacon 由第二升第一。python -B verify.py 的 11 项均通过，覆盖九阶段真实成绩节选、三队并列与修正表中消失的平分。适用固定船队和所列规则版本，训练用弃分额度及重放顺序均有明示。
