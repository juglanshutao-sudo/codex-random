# 棒球逐人得分回查最终独立复验

**通过。** 复验人 `/root/verify_research_final`。环境为 Linux、Python 3.12.14。使用[原评审](review.md)的两个夹具、项目收录的 1984 年比赛及独立的 Retrosheet 逐事件预期表。

| 版本 | 项目源码提交 | basepath.py SHA-256 |
|---|---|---|
| V1 | `f826bd86204924364600802d0258572a03d65b56` | `66a871b53e82ed27e17ed921ee135e3d4ceedaf43b7dab94c470bd7aeb9f13b8` |
| 复验版本 | `dc86f2b7f928590969178ccabc40e608c6b2bf10` | `e81bd697f6f2c3e56c9e4b25126d734d858ef11a05adcce7ea139064653cefa8` |

当前 `verify.py` SHA-256 为 `c6a6184c4ba21ce237351941f1a0591390ab97519067337d9fc02de19c6253f1`。以下在项目目录运行。

```sh
d=$(mktemp -d)
git show "f826bd8:$(basename "$PWD")/basepath.py" > "$d/v1.py"
printf '%s\n' id,CROSS play,1,0,lead,,,D play,1,0,trail,,,W play,1,0,batter,,,S.1-3 play,1,0,next,,,HR > "$d/cross.EVN"
printf '%s\n' id,MULTI 'com,"abc' 'def"' 'play,1,0,b,,,HR' > "$d/multi.EVN"
printf '%s\n' id,MULTI 'com,"abc' 'def"' 'play,1,0' > "$d/error.EVN"
for script in "$d/v1.py" basepath.py; do
  python -B "$script" "$d/cross.EVN" --strict
  python -B "$script" "$d/multi.EVN" --strict
  python -B "$script" "$d/multi.EVN" --json
  python -B "$script" "$d/error.EVN"
done
python -B verify.py
python -B basepath.py examples/DET198404100.EVA --strict > "$d/real.txt"
cmp "$d/real.txt" evidence/real-trace.txt
python -B basepath.py examples/DET198404100.EVA --strict --json > "$d/real.json"
python -B basepath.py examples/DET198404100.EVA --scoring-csv > "$d/score.csv"
cmp "$d/score.csv" evidence/scoring-trails.csv
python -B basepath.py examples/cut.EVN --strict > "$d/cut.txt"
cmp "$d/cut.txt" evidence/cut-trace.txt
python -B basepath.py examples/DET198404100.EVA --game absent
```

| 场景 | V1 实得 | 当前实得 |
|---|---|---|
| 一垒跑者越过留在二垒的前跑者 | 退出 0，随后 HR 确认为 4 分 | 严格模式退出 1，比分 [0,0]，`L4 ... CUT a trailing runner passes the runner from 2`，`L5 ... SKIPPED after L4` |
| 带换行注释后的 HR | 文本 L3，JSON 得分原行 3 | 文本 L4，JSON 得分原行 4 |
| 相同注释后的残缺 play | 退出 2，`line 3: play needs six fields` | 退出 2，`line 4: play needs six fields` |
| 合法同步推进 | — | 11 项测试通过，包含双打两跑者回本垒、后方跑者至三垒和代跑／置垒 |

真实比赛 SHA-256 为 `0256c8ca9dc7b7e2d53933873a9030b04fb07ebd4bf3e8ed4a7531b9c283fc0d`，独立参考表为 `0c6b350395e7028fde709cb5864b2f84a2e9db1d3e7f9bddb6b7997d5510b41e`。实得 `Verified 73 published plays, including every runner ID before/after, every out and all 6 runs.`。17 个半局，比分 [1,5]，文本与归档逐字节相同。

新增得分 CSV 为 15 步，与归档逐字节相同（SHA-256 `e72830ff8b9628ad386a11b9c2b72201c3ad8ef7330e621a1c04446c82c40391`）。逐条重新打开源比赛匹配所有 JSON 事件的物理行；核对 15 步来源均是 play，6 个回本垒终点与得分人和原行对应。依次为 bellb001 第 54 行，evand001、trama001、whitl001 第 59 行，gibsk001 第 65 行，hernl001 第 80 行。替补与加赛置垒由合成测试独立覆盖。

`cut.EVN` 严格模式退出 1，L3 不支持的 `1X2(7E4)` 截断，L4 跳过，L5 新半局恢复；输出与归档一致。不存在的比赛退出 2 并给出 `game 'absent' not present`。可确认范围限于已实现的事件语法，这一次真实核验覆盖一场比赛。
