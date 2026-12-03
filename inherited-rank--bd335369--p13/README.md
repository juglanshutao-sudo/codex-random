# 锁主借位 · Inherited Rank

低优先级的 L 已经拿到锁 A。第 1 拍，高优先级的 H 也要 A，一份与锁无关的中优先级作业 M 同时到达。关掉优先级继承，M 先跑四拍，H 要等到第 8 拍。打开继承，L 立即以 H 的优先级继续执行，H 在第 4 拍就拿到了 A。两次运行都在第 9 拍完成。

## 从一把锁开始

在本目录运行，使用 Python 3.10+ 标准库，实际验证环境为 CPython 3.12.14。

```sh
python3 rank.py compare examples/classic.json
python3 rank.py compare examples/pintos-nest.json --save nested.json
python3 rank.py inspect nested.json 2
python3 rank.py inspect nested.json 4
python3 rank.py explain nested.json H B
python3 rank.py replay nested.json
python3 oracle.py nested.json
```

`compare` 在同一输入上运行两种策略，显示每一拍的 CPU 归属、按发生顺序排列的阻塞区间与新的等待路径。`inspect` 展开指定时刻的全部事件，列出就绪者、锁主、等待关系与各任务的实际优先级。`replay` 用记录内的原始输入重新执行并比对整个记录。`oracle.py` 独立读取记录，按等待图重新计算优先级，并验证作业脚本、CPU 归属、交接和终止原因。演示可以从已保存的 [双锁输出](evidence/pintos-nest.txt)、[第 4 拍的交接明细](evidence/at-4.txt) 或 [完整复盘记录](evidence/pintos-nest.replay.json) 开始。

## 找出 H 的等待时间花在哪里

`python3 rank.py explain evidence/pintos-nest.replay.json H B` 对齐两次运行中 H 的同一次加锁申请。关闭继承时，H 等待的七拍中有三拍运行链外的 X，另外四拍运行当时持锁链上的 L 或 M。开启后，四拍持锁链执行仍需完成，链外三拍消失。报告为每段列出当时的锁主路径、实际拿到 CPU 的作业及其优先级。先打开 [按区间拆解的双锁课例](evidence/v3-nested.txt)，再改变 X 的计算时长验证预测。

同一作业多次申请同一把锁时，可用 `--occurrence 2` 选择脚本里的第二次申请。出现等待环时，报告仅累计到记录终止的已观察拍数，并说明该请求仍未获锁。[成环时的诊断](evidence/v3-open.txt)

## 双锁课例

M 先持有 B，再因 L 持有 A 而阻塞。H 随后要 B。另一个作业 X 的基础优先级介于 M 与 H 之间。设继承打开，沿着同一输入逐拍检查下表。

| 时刻 | 动作 | L 实际优先级 | M 实际优先级 | 接下来执行 |
|---|---|---:|---:|---|
| 0 | L 拿到 A | 1 | 5 | L |
| 1 | M 拿到 B，申请 A 时阻塞 | 5 | 5 | L |
| 2 | H 申请 B，形成 H → M → L | 9 | 9 | L |
| 4 | L 把 A 交给 M | 1 | 9 | M |
| 5 | M 释放 A，H 仍在等 B | 1 | 9 | M |
| 6 | M 把 B 交给 H | 1 | 5 | H |

第 2 拍若只继承一层，L 会停在 5，X 的 7 足以抢占 CPU。读者可以把 [原脚本](examples/pintos-nest.json) 中 X 的计算时长从 3 改为 6，先预测 H 获得 B 的时刻，再运行对照。原输入的关闭、打开两次结果分别是 9 和 6。

| 课例 | 可以检验什么 |
|---|---|
| [经典反转](examples/classic.json) | 首个锁阻塞区间从 [1,8) 缩短到 [1,4)。 |
| [Pintos 双锁嵌套](examples/pintos-nest.json) | 实际优先级传递两级，依赖解除后 L、M 先后恢复。 |
| [Pintos 双捐赠](examples/pintos-multiple2.json) | main 先释放 A；另一把 B 仍有优先级 36 的等待者。 |
| [双锁成环](examples/cycle.json) | 第 1 拍产生闭合的带锁名路径，两种策略均停止并保存已执行前缀。 |
| [递归自锁](examples/recursive.json) | 同一作业第二次申请 A 时得到 `recursive-lock`，与多作业等待环分别记录。 |

## 输入、事件与适用范围

[调度语义和格式](SEMANTICS.md) 规定同拍到达、零时长锁操作、任务号并列、锁交接和开放阻塞区间。模型处理手工编写的一次性作业以及非递归、独占的互斥锁。它可以逐步解释一条给定脚本的因果过程。真实内核的时钟中断开销、多核运行、作业实测时延和学习成效均未测量。公开课程用例的锁操作结构与这里补充的离散时间参数见 [来源](SOURCES.md)。

## 复现

```sh
python3 -B v0.py
python3 -B verify.py
python3 -B review_probe.py
python3 -B verify_explain.py
python3 -B oracle.py evidence/*.replay.json
```

第一条检查静态捐赠及撤销；第二条比对五个归档、手算轨迹、固定种子生成的 160 份脚本与篡改负例；第三条复验独立评审反例；第四条检查请求归因、重复申请与开放区间；最后一条只执行独立核验。详情见 [阶段记录](STAGES.md)、[验证输出](evidence/v1-check.txt) 和 [独立评审入口](reviews/README.md)。
