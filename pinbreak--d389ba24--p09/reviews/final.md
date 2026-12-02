# P09 断钉棋独立终验

**通过。** 初评 B 的两个问题均已复验。评审者 /root/check_c 未参与实现。使用 git archive 提取冻结提交 `61afe625692af72ea6b0cd543125c3253c0c5e91`，在单独目录、Linux 与 Python 3.12.14 下操作程序。以下命令从该目录运行，D 为新建临时目录。

| 复验项 | 实际操作与结果 |
| --- | --- |
| 全空残局 | 以 `...` 开局，创建棋谱，再从文件续局和重放。三处均宣告后手胜，棋谱为零手。 |
| 无必胜手时的提示 | 双人局面 `XXX.X.XX` 输入 hint，三段值 3、1、2 异或为零，程序提示可在位置 1 拿一枚，展示 `.XX.X.XX` 并说明对手会有制胜回应。 |
| 双人实玩与恢复 | 依次输入 7 2、1 2、quit，恢复后走 5 1、3 1。重放恰有四手，异或值依次为 0、2、0、1、0，后手胜。 |
| 与大师对弈 | 以 `XXX.XX`、种子 19 执后。电脑首先从位置 1 拿一枚，我误点已空的 1 后可继续操作。大师的三次行动都交给我零局面，五手后电脑获胜，回放可读。 |
| 战术课 | 种子 9 的首题尝试 1 1，系统给出对手从 3 拿一钉的反击。读提示后依次以 6 1、6 2、8 2 解完三课，报告完成 3/3、首次独立 2 题。 |
| 证书 | 对 `XXX.XX` 求解，报告两种制胜手，独立校核器确认八种合法后继。删除 options 最后一项再校核，返回 2 并指出 options 不符。 |

```sh
D=$(mktemp -d)
python -B pinbreak.py play --board ... --save "$D/empty.json"
python -B pinbreak.py resume "$D/empty.json"
python -B pinbreak.py replay "$D/empty.json"
printf 'hint\n7 2\n1 2\nquit\n' | python -B pinbreak.py play --board XXX.X.XX --opponent local --save "$D/game.json"
printf '5 1\n3 1\n' | python -B pinbreak.py resume "$D/game.json"
python -B pinbreak.py replay "$D/game.json"
printf '1 1\nhint\n6 1\n6 2\n8 2\n' | python -B pinbreak.py drill --seed 9
python -B pinbreak.py solve XXX.XX --certificate "$D/cert.json"
python -B pinbreak.py verify "$D/cert.json"
python -B -m unittest -v
```

9 项测试全部通过，包含对宽 12 的所有 4,096 个占用掩码的独立验证。结论适用于普通胜制、单横排和程序支持的盘宽。训练成绩仅记录这三题。
