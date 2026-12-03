# P14 终审 · 系统与交互

## 首次看 V3 截图

在读取新版说明和源码前，实际打开 desktop-v3.png、narrow-v3.png、play-v3.png。桌面与窄屏均能看出目标为 0，基茎 BRB 值 3/4。只取 C 后差 1/4，用 1/5 边；再取 D 后差 0，用 4/5 边，和屏幕标出的最少 4 条一致。加号标出已取枝，成功后显示 seal FILE、play B|R、drop LETTER。两种尺寸下命令完整。对局画面的可走边现在显示成可以照抄的 cut a1、cut a3、cut b2；workshop 列出造题、拼合、调平、继续和回放入口。截图直接支持这些观察，双解是否均可完成、封存文件是否可重开另行实操。

## 被审版本及判定

2026-12-03 UTC，29e7fd4039bb6d6e97886cede8a6189d55bc5147，CPython 3.12.14。git diff 对所审目录为空；将此版本的 41 个受控文件复制到临时目录并逐一复核 Git blob 哈希。查阅 cli.py、play.py、puzzle.py 和 verify_puzzle.py。

| 实操与预期 | 结果 |
|---|---|
| 原两边 auto/tip 的旧输入，从 play 读提示、打开 workshop，照提示执行 cut auto；reset B 后执行 auto | 屏幕逐字列出 cut auto 与 cut tip；第一条剪根，2→0 且 tip 坠落，第二条自动剪梢，2→1。workshop 明示 balance、play SAVE、replay SAVE 并提示在 shell 运行。首轮歧义和入口问题已关闭。 |
| 默认 puzzle，依次 take A、take B、seal AB.grove、play B，auto 到终局、save AB.match、quit 返回工作台；对 C、D 分支改用 play R | 前一解用 5 条边，后一解用 4 条，最优均标 4；输出图分别有 8、7 条含底茎的边。独立 show 均报 0。两盘均打 4 刀，蓝先红胜、红先蓝胜，两个 match 分别从外部 replay 逐刀通过。篡改第一刀 after 后退出 1，明确指出 move 1。 |
| 未解时 seal；take E、hint、drop E；重复取 A；超过预算；另 forge 一题 | 未达标封存被拒且无文件。独取 E 时提示 drop E，重复零件、超额均给出原因。`forge my.puzzle --base BR --target=-3/4 --budget 4 --rack RRBB B RB` 成功，取 A 封存得 −3/4。把预算改 3 无解，退出 1，原题字节保持一致。 |
| 首轮 ±5/8 再造茎、sum 至零、balance 至零；对正、负、零分别换先手；重开默认局的中途存档，实玩双支撑图 | BRBR / RBRB，补差 −5/8。六局赢家依次为蓝蓝、红红、后手后手。默认局重开后蓝胜并 Verified 3 moves；共享支撑依次剪 west、east，坠落依次为 none、crown。 |
| `python -B verify.py`、`python -B verify_puzzle.py`、V0 生成 CSV 与归档 cmp | 5+4 项全部通过，V0 逐字节相同。 |

**终审结论。** 首轮两个问题已按原条件复验关闭。可从同一工作台得到至少两种不同成本的拼合，封存、实玩、保存与逐刀复核连通。适用范围为公开的有限红蓝图与最多 12 件的零件架，当前范围内无未闭项。
