# 阶段与证据

## V0 · 能否解释撤销范围

先把 M→L、H→M、另一名等待者 S→L 放入小图，逐步移除等待边。目标为传递后 L、M 同为 9，解除内层等待后 L 退回 1，释放一把锁但 S 仍等另一把时 L 应保留 6。独立保留 [原型](v0.py) 和 [原始输出](evidence/v0.txt)，运行 `python3 -B v0.py`。V0 没有事件时间、交接或 CPU 选择，因此不能单独证明协议行为。

## V1 · 脚本、双轨迹与复盘

加入离散单核调度、原子交接、前向固定点、等待环见证、独立核验器、五个输入以及同拍查看命令。使用 CPython 3.12.14。分别运行以下命令获取难点的直接证据。

```sh
python3 -B rank.py compare examples/classic.json
python3 -B rank.py compare examples/pintos-nest.json
python3 -B rank.py inspect evidence/pintos-nest.replay.json 4
python3 -B rank.py replay evidence/cycle.replay.json
python3 -B oracle.py evidence/*.replay.json
python3 -B verify.py
```

[经典反转](evidence/classic.txt) 中 H 等待 7 拍和 3 拍；[两级传递](evidence/pintos-nest.txt) 中 H 等待 7 拍和 4 拍；[多捐赠](evidence/pintos-multiple2.txt) 的 main 到第 5 拍释放 B 才撤销优先级 36。[环轨迹](evidence/cycle.replay.json) 在第 1 拍给出 L 经 B 到 H、H 经 A 到 L 的两条边。五份归档的 154 个事件通过逆向可达与脚本核验。160 份固定种子生成输入给出 320 次运行，其中 268 次结束、52 次出现等待环，共核对 9,540 个事件。8 个被修改的记录与 5 个不合格式的指令被拒绝。详见 [命令输出](evidence/v1-check.txt)。

独立审查待主写者锁定版本后派发。审查结果及进一步修订留待后续轮次记录。
