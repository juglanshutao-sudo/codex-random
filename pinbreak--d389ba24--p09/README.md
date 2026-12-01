# 断钉棋 · Pinbreak

在一排钉子中拿走一枚，或拿走相邻两枚。空位会把两侧永久分开。两人轮流行动，拿走最后一枚的人获胜。试从 `XXX.XX` 的左端拿一枚，观察如何在两组等长钉列上回应对手。

## 玩一局

需要 Python 3.10 或更高版本，使用标准库，无外部服务。

```sh
python pinbreak.py play --board XXX.XX --save match.json
python pinbreak.py resume match.json
python pinbreak.py replay match.json
python pinbreak.py solve XXX.XX --certificate options.json
```

输入 `1 1` 表示从第 1 位拿一枚，`5 2` 表示拿第 5、6 位。坐标自始至终固定。`hint` 提示一着并列出各连段的 Grundy 值，`quit` 离席。指定存档后每次行动都会以文件替换的方式写入。恢复时验证初盘和全部落子。电脑按种子、当前盘面和手数作平手选择，因此恢复同一局可重现其回应。

默认大师只要存在制胜手就会选其中之一。在 `--opponent rookie` 下，电脑等概率选合法行动。用 `--opponent local` 双人轮流输入，`--seat second` 对电脑执后，`--seed 19` 更换电脑的平手选择。你也可以从任何由 X 和 . 构成、长 1–256 的残局开局。棋谱只记录合法行动，不保证记录中的行动确由某人或电脑选择。

## 三个残局

| 初盘 | 挑战 |
| --- | --- |
| `XXXXX` | 取中钉后观察左右两段。 |
| `XXX.XX` | 找出两种可令对手收到零异或值的取法。 |
| `XXXX.X` | 两列长度不等，先判断先手是否仍有必胜着。 |

复盘将每一手区分为维持制胜、在劣势中无制胜着、错失制胜手。附[一局实录](evidence/session.txt)、[可重开的棋谱](evidence/game.json)和[完整后继证书](evidence/proof.json)。

## 为什么提示可信

连段长 n 的任何合法手都可表示为拿走一或二钉，余下两列长 a、b。先计算所有子局面 G(a) XOR G(b)，取集合中最小未出现的非负整数，得到 G(n)。各连段的值异或到一起，就得到当前局面的值。空盘的值为零，非零盘面总能交出零，零盘面的所有选项均非零。中心对称位置可共享计算，导出的选项表仍保留每个真实坐标。单列求表至宽 W 需 O(W²) 时间，缓存 W+1 个量。限定普通胜制，不含最后一手输的变体。

## 参照与取舍

- 查阅 CGSuite 的项目说明。它将 Kayles 放在可编程的组合游戏规则库中。本作专注单一规则，把求值与一局中每次实际坐标选择联结。未在此环境运行 CGSuite。[Combinatorial Game Suite](https://www.cgsuite.org/)
- 查阅 CP-Algorithms 的 Sprague–Grundy 推导及独立子局组合流程。以直接位掩码博弈树校验分段算法，质疑实现中的分裂、反射与终局边界。[Sprague–Grundy theorem](https://cp-algorithms.com/game_theory/sprague-grundy-nim.html)
- 阅读 OEIS 原始记录 A002186，将其中的 Kayles 已知值用于回归检查。算法从规则计算，可随盘面生成逐手见证。没有利用最终周期跳过推导。[A002186 原始记录](https://github.com/oeis/oeisdata/blob/main/seq/A002/A002186.seq)

本项目价值在于可玩的完全信息策略游戏，也是可抽查的博弈论教材。已有理论及规则均有上列来源。实现、中文提示、残局说明及示例对局在本批次独立编写。负责人为 /root/p09。

## 验证记录

V0 验证分段算法能否在钉子消失形成多个缺口时仍保持完全正确。独立的位掩码博弈树对 4096 种宽 12 的盘面作完整 mex 计算，同时核对每个合法后继的分段预测，并比对公开数列前 12 项。[运行记录](evidence/v0.txt)

V1 加入两种电脑、双人轮流、可恢复棋谱、提示与证书。实走双人完整对局并从磁盘复盘，另有独立进程执行中途离席恢复、非法棋谱及极限盘宽测试。运行 `python -m unittest -v`。[运行记录](evidence/v1.txt)
