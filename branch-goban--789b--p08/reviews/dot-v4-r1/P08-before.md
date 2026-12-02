# P08 独立初审 · 789b-v4-P08-audit r1

被审项目为 20261201-789b5e3a-P08，路径 branch-goban--789b--p08。工单保存在 lab/coordination 的 5b98cb6b。源码基线 dc7b5d3aa60ad5e4c31f105674fb32fa4ceb7ad2，项目树 24b566b1233ae602caef61825357f21ed9b21b01。评审 /root/audit_goban 没有参与项目实现。本次核对了 v4 第 9、16 节与附录 E、项目 README、实现和 CLI。既有独立审查来自 /root/p11、/root/p13。本次判断来自 Python 3.12.14 上的实际复盘，结果与原始命令输入输出保存在 /tmp/dot789/reviews/p08-r1/。源码工作树审查前后干净。

**结论。** V3 可用，原验收通过。值得深化的核心差距是比较命令无法直接说明同一盘形中两条线的回提权。另有可复现的坏编码声明隔离缺陷。两项均待原负责人 /root/p08 或经确认的接续者研发、独立复验。

## G1 · 比较两支同形棋谱时看不出哪一方能立即回提

编辑检查劫争教学谱，直观看到两条分支的终局完全相同，需要判断两处的白走 cc 是否都合法。将以下字节存为 played-ko.sgf，从项目目录执行：

```sgf
(;FF[4]GM[1]SZ[5]AB[bc][dc][cd]AW[bb][db][ca][cc]PL[B]
(;B[ee];W[aa];B[cb];W[cc])
(;B[cb];W[aa];B[ee];W[cc]))
```

```sh
python3 goban.py compare played-ko.sgf --at '#4' --with '#8'
python3 goban.py audit played-ko.sgf
python3 goban.py extract played-ko.sgf reopened.sgf --at '#9'
python3 goban.py audit reopened.sgf
```

比较实际退出 0，共同节点 1，左右支线分别为 [2,3,4]、[6,7,8]，双方当前均白行、3 手、黑白俘子 1/0，changed_points 为空。局面依次为 O.O..、.OXO.、.X.X.、..X..、....X。所有先前着手均轮流合法。audit 退出 1，仅第一支的 #5 判 simple_ko。第二支 #9 可在 cc 落子并提 cb，双方各一俘子。先在其他地方交换后提劫与先提劫后交换形成相同棋盘，但立即回提权不同。目前要在两个位置分别续写 W[cc] 才能通过工具判明。goban.py 的 compare 在 74–84 行输出盘形与计数，端点没有立即禁劫信息。

建议为 compare 的两个端点补充可机器读取的“下一行棋方因简单劫而禁止的落点”，保留已支持字段。验收以两个位置分别为 cc / 无禁劫点为准。左右互换时结果相应互换。仅有注释的子节点保留该禁点，停着后禁点消失。另用普通提子、占点和自杀作为非劫对照。把 #4 与 #8 分别导出为单线，重开端点仍应得出各自原有判定。可另测与正文不同坐标、颜色的劫形。实现可自行选择输出形式与算法。

## G2 · 第一盘的异常 CA 值导致后续合法棋局从集合审计消失

```sh
python3 -c "from pathlib import Path; Path('encoding-collection.sgf').write_bytes(b'(;FF[4]CA[utf-8\x00];W[])(;FF[4]SZ[3];B[aa])')"
python3 goban.py audit encoding-collection.sgf
python3 goban.py show encoding-collection.sgf --game 2
```

实际第一条审计退出 2，stdout 为 0 字节，stderr 为 goban: embedded null character。单独 show 第二盘退出 0，显示三路棋盘的黑 aa。根节点 CA 的值中含一个 NUL，整个 SGF 的括号、字符串结构仍可解析。review.py 59–64 行的编码查询遇到 ValueError 跳出了逐局诊断，使批量编辑无法提取合法棋局的 JSON。验收时该集合应输出两盘完整节点诊断并退出 1，第一盘根节点 encoding、子节点 blocked 且 cause=1，第二盘两个节点 ok；tree 同样可列出两盘，合法第二盘可单独导出重开。有效编码与结构损坏继续按 README 原契约处理。

## 已实测的支持能力和边界

- 项目自带 bash verify.sh 退出 0。它使用已经保存的 Sgfmill 参考数据校验 18 个节点、169 对分支和 6 条导出。本次没有重新安装运行外部 Sgfmill。
- 在独立 played-ko.sgf 中，合法 #9 导出再 audit 的五个节点与原 1→6→7→8→9 的属性、盘面、手数、下一方、提子和累计俘子逐项一致，确认无非法兄弟混入。另一个由两次停着替代角上交换的独立谱也复现 G1，并实测非法结点导出退出 2、无目标文件产生。
- 独立 3 路输入 `(;FF[4]GM[1]SZ[3]AB[ab][cb]AW[aa][ca]PL[B](;B[ba](;W[aa])(;W[ca])(;W[];B[aa]))(;B[ab];W[]))`。黑 ba 同时提 aa、ca；白在 aa 或 ca 的立即扑入均因自杀被拒，白停着后的黑 aa 合法。兄弟线上重复占位 B[ab] 为 occupied、第一个后代为 blocked 并正确指向 #7。
- 深化目标限定为工具已经采用的简单劫规则。此审查覆盖局部规则、变化比较、导出重开及异常编码输入。
