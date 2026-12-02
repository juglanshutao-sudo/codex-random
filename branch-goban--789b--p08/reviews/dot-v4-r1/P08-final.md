# P08 独立终审 · 789b-v4-p08-final r1

**结论：在工单约定范围内通过，G1 与 G2 已关闭。** 审查对象为 20261201-789b5e3a-P08；工单来源为 lab/coordination 的 4ad862ad。评审 /root/audit_goban 承担了独立初审与本次终审，没有参与实现。初审基线为 dc7b5d3aa60ad5e4c31f105674fb32fa4ceb7ad2，本次源码为 02bb385332b23fdb4278e20159c4fd5f1aadacf8，项目树为 479aaf7559570d1850e625c5c20b248d3550362d。验证使用 Python 3.12.14，从指定提交的项目子树运行 git archive，解包到临时目录。整个独立脚本通过 28 次 CLI 调用检查两个问题；项目的 bash verify.sh 也以 0 退出。远端整合另由协调者核对。

## G1 · 同盘形两条支线的立即回提权

独立初审谱如下。保存为 played.sgf，在项目目录执行后列命令。

```sgf
(;FF[4]GM[1]SZ[5]AB[bc][dc][cd]AW[bb][db][ca][cc]PL[B]
(;B[ee];W[aa];B[cb];W[cc])
(;B[cb];W[aa];B[ee];W[cc]))
```

```sh
python3 goban.py compare played.sgf --at '#4' --with '#8'
python3 goban.py compare played.sgf --at '#8' --with '#4'
python3 goban.py audit played.sgf
python3 goban.py extract played.sgf immediate.sgf --at '#4'
python3 goban.py compare immediate.sgf --at main --with main
```

实跑结果为共同祖先 1、changed_points 为空。左端的 simple_ko_forbidden 为 cc，右端为 null；调换比较方向后精确对调。逐字段对比初审保存的 V3 JSON，所有原有值一致。实际落子进一步证实：#5 的白 cc 返回 simple_ko，#9 的白 cc 合法并提 cb。非法端点参与比较仍退出 2。

从同一输入分别导出 #4、#8、#9 三条线，重开后分别保留 4、4、5 个节点，与原祖先链逐节点核对了属性、盘面、手数、行棋方、俘子、当手提子和警示。重开的端点禁劫点依次为 cc、null、cb。最后一个结果是白方实际回提后，黑方立即反提受禁。

独立另造 7×6 反色且平移的棋形。根为 `(;FF[4]GM[1]SZ[7:6]AW[cd][ed][de]AB[cc][ec][db][dd]PL[W];W[dc];C[Black next]…)`。将每个交点各生成一个黑方续手作为兄弟分支，实际枚举全部 42 着，唯一被 simple_ko 拒绝的是 dd。比较报告同为 dd，添加注释保持禁点、停着解除禁点、PL 改指定行棋方与实际改摆的对照均正确。另造三路两子同时被提的普通棋形，实际出现 suicide 和 occupied 诊断，比较端点的禁劫点均为 null。

## G2 · 异常编码声明的集合隔离

```sh
python3 -c "from pathlib import Path; Path('games.sgf').write_bytes(b'(;FF[4]CA[utf-8\x00];W[])(;FF[4]SZ[3];B[aa])')"
python3 goban.py audit games.sgf
python3 goban.py tree games.sgf
python3 goban.py show games.sgf --game 2
python3 goban.py extract games.sgf game2.sgf --game 2
python3 goban.py audit game2.sgf
```

V3 的 audit 对原始输入退出 2、stdout 为空。本次 audit 与 tree 均退出 1，列出完整两盘。首盘根节点 encoding，后代 blocked，二者 cause 都为 1；次盘两节点均为 ok。show、合法次盘的新文件导出、导出后 audit 均退出 0，次盘单线盘面与源数据逐节点一致。独立构造的 ISO-8859-1、US-ASCII、UTF-8 三盘正确显示 café、Yes、围棋。非 ASCII 声明与未知编码分类为 encoding；同节点有两个 CA 值继续报告 cardinality。字符串未闭合的结构错误仍退出 2，stdout 为空。

## 运行证据

本次解包与证据都在 /tmp/dot789/reviews/p08-final-r1/。独立脚本是 independent.py，日志为 independent.stdout；cases/ 内有全部输入、导出的棋谱、每次 CLI 的 stdout/stderr、退出码 codes.json。项目自检原始输出为 regression.stdout，它包含已有 169 对分支及 6 次导出回归、新版 49 种局面的自检结果。本报告关于 G1/G2 的结论来自上面列出的公开入口实测。
