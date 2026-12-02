# P06 产品独立评审

独立评审丙，实际 task ID `/root/science_repro`，未参与实现。2026-12-01 UTC，Linux x86_64、CPython 3.12.14。审查 V1，commit `30a95168b7d5896f34635206f2c70477640a4b77`、项目 tree `508f6c56d592304e8699fd47c4d5e7c4c21bb1eb`。从冻结的 tenth-frame--deda--p06 目录运行，以 `/tmp/independent-deda/p06` 保管独立记录。

## 公开样例与实现

```sh
python3 ledger.py show examples/usbc-150.json
sh examples/demo.sh > /tmp/independent-deda/p06/demo.txt
diff evidence/demo.txt /tmp/independent-deda/p06/demo.txt
python3 evidence/probe.py
python3 -m unittest discover -s tests -v
```

USBC 赛例末行为“完赛 · 150 分”。demo 与提交的逐命令输出一致。probe 枚举 241 种合法终格，报告将所有补球当新架会多接受 45 种。十项测试均通过，包括并发写入。核读 tenpin.py 的 next_rack、replacement、rows 和 ledger.py 的历史重放及目录锁。局内改格保留后续格号，未决累计导出为空，读写分开重放和原子替换与现场观察相符。

## 独立端到端挑战

从一局满分赛同时挑战前格重算、终格退回未完、旧架上仍余十瓶、失败后的交易完整性及重开导出。实际以独立子进程逐条执行下列步骤。

```sh
game=/tmp/independent-deda/p06/game.json
python3 ledger.py new "$game"
python3 ledger.py roll "$game" X X X X X X X X X X X X
python3 ledger.py export "$game"
python3 ledger.py fix "$game" 9 8/
python3 ledger.py show "$game"
python3 ledger.py fix "$game" 10 X-
python3 ledger.py show "$game"
python3 ledger.py export "$game"
python3 ledger.py roll "$game" X
python3 ledger.py roll "$game" /
python3 ledger.py export "$game" > /tmp/independent-deda/p06/closed.tsv
python3 ledger.py history "$game"
```

初次导出 300 分。9 格由全中改为补中后，重开为 278 分。终格改为 X- 后，下一球提示“第 10 格第 3 球 · 同架 · 余 10 瓶”，本格两项记分字段都为空。将 X 投向旧架返回 2，stderr 标明“X 只用于新架”，失败前后游戏文件逐字相同。改用 / 结账，通过 csv.reader 重新打开的 TSV 末四行如下。

| 格 | 记号 | 格分 | 累计 |
|---|---|---:|---:|
| 7 | X | 28 | 208 |
| 8 | X | 20 | 228 |
| 9 | 8/ | 20 | 248 |
| 10 | X-/ | 20 | 268 |

history 共四次成功事件：12 次全中的一次批量录入、改第 9 格、改第 10 格、单球续录。失败的 X 没有生成事件。

## 参照与结论

IBF 的球架和红利规则覆盖了上述旧架挑战；USBC 教学局提供外部的逐格基准；Brunswick 柜台工作流中的按格改分和回算可在 CLI 实现。现场硬件、赛事裁定及多球员操作均超出当前单局复核场景。支持 V1 的单人离线复核目标，无需为这些外部条件阻断交付。历史记录可由持有人修改，适于教学及人工复核。未实测 macOS。
