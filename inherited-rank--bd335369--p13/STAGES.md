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

## V2 · 让两个入口接受同一种脚本，并保护场景文件

按 [独立评审](reviews/system-v1.md) 的输入在冻结提交 `ce00677463e52d3c1cd151089ddd8ec93186ecd5` 的源码副本运行 `python3 -B review_probe.py --observe`。把 `unlock` 改成 `dance` 时，核验器曾给出成功，重放器报错。向原场景、其符号链接及硬链接保存时都改写了原脚本。

抽出纯输入语法模块，两入口现在先校验同一种脚本，并在展开 CPU 令牌之前检查容量上限。核验算法仍独立读取事件、判断调度并逆向检查捐赠。保存前验证输入与输出是否同一文件；成功时以同目录临时文件原子替换目标，失败时清理临时文件。合法脚本触发的无权解锁仍可保存和独立核验。

在本目录运行 `python3 -B review_probe.py` 和 `python3 -B verify.py`。非法指令在两个入口均返回 1，三种路径别名收到诊断且场景摘要不变。无效输入不会生成目标或覆盖原记录。核验在本地 Linux 文件系统执行。[修复前](evidence/v2-before.txt) · [同输入修复后](evidence/v2-after.txt) · [既有场景回归](evidence/v2-check.txt)。

## V3 · 把一次锁申请的每一拍分配给持锁链或链外执行

V1 可以查看一个时刻，学生若要回答“H 的七拍有几拍被 X 使用”，需要定位两次交接、逐拍抄写 CPU 并跟随变化的锁主。借鉴 Rendezvous Rings 的逐对象配对和 History Witness 的可重放证词，加入 `rank.py explain`，输入现有记录、作业与锁，可选同一锁的第几次请求。对两种策略逐段列出从该任务到最终持锁者的路径、CPU 归属及优先级；遇到等待环明确标出只观察到的前缀时长。

```sh
python3 -B rank.py explain evidence/pintos-nest.replay.json H B
python3 -B rank.py explain evidence/cycle.replay.json H A
python3 -B verify_explain.py
```

双锁案例中，关闭策略的七拍拆为 X 三拍、L 两拍、M 两拍；开启后为 L 两拍、M 两拍。把 X 的计算量从 3 改为 6，只增加关闭策略的三拍链外执行。再让 X 优先级高于 H，则两种策略都含两拍链外执行。另检验重复申请、零拍交接、截断前缀、递归自锁、未执行请求。归因以每拍的真实运行作业及当时的等待图为准，未进行真实内核测时。[双锁原始诊断](evidence/v3-nested.txt) · [等待环原始诊断](evidence/v3-open.txt) · [回归记录](evidence/v3-check.txt)。
