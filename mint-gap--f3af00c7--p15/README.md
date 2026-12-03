# 铸数棋 · Mint Gap

本项目 V3 已通过独立复验。[审查报告与受审版本](REVIEW.md)

两人共用终端，在 1 到 M 中轮流选一个旧币无法拼出的数字。每种币都可以反复使用，选 1 的人立刻输。上限 M 是这一版本的自定义规则。你可以查询某个数字首次封锁的回合、玩家、币值与等式，也可以带走整盘棋谱和一份可独立重算的残局证明。

## 开始玩

在本目录用 Python 3.10 以上运行。已在 Linux、Python 3.12.14 实测，无第三方依赖，无网络要求。

```sh
python mint.py demo
python mint.py play --limit 18 --save game.json
python mint.py play --resume game.json --save game.json
python mint.py replay examples/game.json
```

输入数字落子。输入 `? 12`，刚选过 4 的局面会给出 `12 = 4×3` 和首次来源。输入了封锁数字会看到原因，并由同一玩家重选。输入 `hint` 获取精确判断，`q` 离开。已指定 `--save` 时每手自动写入该路径。两人盘支持 1 ≤ M ≤ 512；选 1 后即终局，哪怕盘上还有空缺。只剩 1 时系统指出将落败的玩家，该玩家输入 1 结束本局。下列命令可从已走过 4、5 的位置接手。

```sh
python mint.py play --limit 12 --moves 4 5
python mint.py board --limit 35 --moves 4 5
python mint.py proof --limit 12 --moves 4 5 --out my-proof.json
python mint.py check my-proof.json
```

## 为什么这一手有用

选 4 后 4、8、12 同时消失。下一位选 5，9 与 10 也随之封锁。这块盘的切分会受一枚币全局牵动。按金额递增更新闭包，保存首次到达每个金额时的前驱；沿前驱倒推，即得当时已经可用的完整组合。每手至多扫描 M 项。证明求解按可表示集合记忆化，仅在 M ≤ 12 的有限盘穷举，状态数随上限增长。W 指轮到的一方能确保胜利，树中保留一手及其败局子树；L 列出**全部**合法回应，包含 1 的立即败边，每种安全回应都导向 W。核对器用广度优先搜索重新生成每个节点的合法集合，逐边检查，无需求解器的缓存。棋谱保留完整手顺，审阅时重放验证每一着。

## 对照与边界

- Conway 的原始玩法提供落子合法性与毒币规则。本作有上限，证明仅适用于文件内的 M 和起始手顺。[More Games of No Chance，p. 32](https://library2.msri.org/books/Book42/files/conway.pdf#page=2)
- Sicherman 的 4、5 算例有六个空缺 1、2、3、6、7、11。测试在 M=35 逐数重建此例。查询强调一条首次封锁证据，目前不枚举所有组成方式。[Theory and Practice of Sylver Coinage，§1](https://math.colgate.edu/~integers/cg2/cg2.pdf)
- 数值半群树论文的图 1 和 N/P 递推提供对照。有限盘由自身合法后继递归，每张胜证只保留一种制胜应对；树保留每一条分支的阅读顺序，亦可按闭包合并以减少重复核验。[Tree of Numerical Semigroups and Sylver Coinage](https://vadim.sdsu.edu/bamp3.pdf)

## 复现与阶段

```sh
python history/v0.py
python -m unittest -v
python mint.py check examples/proof.json
```

V0 先验证完全背包方向和等式有效性。对 M=1…10 的 1,023 组子集与独立 BFS 比对，并覆盖只用三枚 4 组成 12 的回归例。[核验证据](evidence/v0.txt)

V1 加入完整对局、可恢复存档、回放、首次封锁溯源及独立验树命令。在 M≤10 重放了 45,491 条非终局历史及每条对应的毒币终局，对 237 种（上限、空缺集合）核对生成证明；测试也拒绝缺少回应的败证。实玩记录含非法落子 10 后恢复、提示、终局和存档回读。此版由批次负责人在提交 bc3a42c9 独立实玩，确认了旧棋谱覆盖问题与证明重复情况。[测试](evidence/v1-tests.txt) · [完整操作记录](evidence/v1-play.txt) · [回放](examples/game.json) · [4、5 局面胜证](examples/proof.json)

## 存档、分支与逐手拆解

V2 修正 MG-01。首轮复现中，新局以已有八手棋谱为目标、直接 EOF 就将手顺清空。现在新局以不覆盖方式发布；续局须明确同时传入同一路径的 `--resume` 和 `--save`。若想从旧局分叉，以尚不存在的文件为目标。每手先在同目录写完整临时文件并冲刷到磁盘，再原子替换。抢占锁的并发写入会被拒绝，滞后的会话也会检测到另一个会话已落子。实测新局碰撞前后字节摘要相同，同路径续局可正常追加。模拟磁盘只写完前九字节即报错、冲刷失败和替换失败都保全旧记录。[实玩与摘要](evidence/v2-save.txt) · [阶段测试](evidence/v2-tests.txt) · [相对 V1 的存档修正](history/v2-save.patch)

存档使用支持硬链接及同目录原子替换的本地文件系统。写手若在更新中被强杀，可能留下同名加 `.mint-lock` 的空目录；先确认已无写入程序，再移除该空锁目录并重开棋谱。存档同步覆盖常规写入失败，设备突然断电后的目录持久性取决于文件系统。

V3 对应 MG-02。以可表示数集合为节点身份，另存共享状态的有向无环图（DAG）。节点 ID 是闭包位集的十六进制表示，含金额 0；检查器按手顺用 BFS 重算每条边指向的闭包，拒绝缺失的败方回应、跳转到错误闭包、循环和孤立记录。每个新局面验证一次。M=12 空局策略树含 1,164 个节点，共享图只需 74 个，同一缩进格式从 678,993 字节减至 16,703 字节。M=1 无共享机会，图额外花费 49 字节。两个格式均可用 `check` 核验和 `line` 拆解。[六种局面对照](evidence/v3-proofs.csv) · [最新回归检查](evidence/v3-tests.txt)

```sh
python mint.py proof --encoding dag --limit 12 --moves 4 5 --out my-dag.json
python mint.py check examples/opening-12-dag.json
python mint.py line examples/four-five-dag.json --replies 6 3 1
python mint.py line examples/four-five-dag.json --replies 7 3 1
python history/compare_proofs.py
```

逐手拆解先验完整证明，再让必胜方沿证书落子。`--replies` 按顺序指定必败方每次应手，未指定的回合取最大合法数。4、5 后，制胜方选 11。对手防 6 则应 7，防 7 则应 6，两支汇入相同闭包，最后都迫使玩家 2 选 1。自定义防守不合法或多于终局回合时会报错。[两条实战分支](evidence/v3-lines.txt)

负责人 P15，批次 20261202-f3af00c7，目录 mint-gap--f3af00c7--p15。源码、测试和示例均为本项目原创，采用 MIT 许可。文献保留原作者权利。实现与验证使用 Python 标准库、bash 及 unittest。
