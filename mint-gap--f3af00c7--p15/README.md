# 铸数棋 · Mint Gap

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
- 数值半群树论文的图 1 和 N/P 递推提供对照。有限盘由自身合法后继递归，每张胜证只保留一种制胜应对；不同走法到达同一闭包时，导出树可能重复子树。[Tree of Numerical Semigroups and Sylver Coinage](https://vadim.sdsu.edu/bamp3.pdf)

## 复现与阶段

```sh
python history/v0.py
python -m unittest -v
python mint.py check examples/proof.json
```

V0 先验证完全背包方向和等式有效性。对 M=1…10 的 1,023 组子集与独立 BFS 比对，并覆盖只用三枚 4 组成 12 的回归例。[核验证据](evidence/v0.txt)

V1 加入完整对局、可恢复存档、回放、首次封锁溯源及独立验树命令。在 M≤10 重放了 45,491 条非终局历史及每条对应的毒币终局，对 237 种（上限、空缺集合）核对生成证明；测试也拒绝缺少回应的败证。实玩记录含非法落子 10 后恢复、提示、终局和存档回读。独立审查待执行。[测试](evidence/v1-tests.txt) · [完整操作记录](evidence/v1-play.txt) · [回放](examples/game.json) · [4、5 局面胜证](examples/proof.json)

负责人 P15，批次 20261202-f3af00c7，目录 mint-gap--f3af00c7--p15。源码、测试和示例均为本项目原创，采用 MIT 许可。文献保留原作者权利。实现与验证使用 Python 标准库、bash 及 unittest。
