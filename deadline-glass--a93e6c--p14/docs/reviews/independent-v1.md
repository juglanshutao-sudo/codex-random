# Deadline Glass 独立运行评审

评审对象为 20261201-a93e6c-P14，评审人 /root/review_runtime，2026-12-01 UTC。用 git archive 单独解包 0a4adfbb4153a2ca20b6f33bc91729edb84bf5f5 的 deadline-glass--a93e6c--p14 目录。Linux 6.18.64 x86_64、Python 3.12.14，仅标准库。读了 engine.py 的 release/deadline/ready 三个堆、截止结算、时间查询及 CPU 服务记账，并检查 glass.py 中轨迹重算、原子保存和各查询命令。

**结论**　此快照在所测的单处理器、可抢占、零切换成本、有限整数窗口模型内通过。独立逐格复算与导出的 26 个 CPU 格和两策略各 9 个作业的完成、响应、剩余、失约欠账全部一致。未发现需阻断该范围交付的问题。

## 原有证据与公开课题

在项目目录运行 `./verify.sh`，10 项测试通过，含 500 组固定种子 × 两策略的逐格对照。另用 run 重新导出 Uppsala H=9 的 FP 轨迹，与存档逐字相同；replay、at、explain、jobs 都能仅凭保存的轨迹再打开。35 格窗口的首分岔在时刻 5；FP 的 B#1 在 7 欠 1 格、8 完成，EDF 无失约。公开课件幻灯片 15、18、20 的任务参数、优先级及 EDF/RM 差异符合项目描述。德累斯顿习题的 Dynamic Priorities (a) 要求对三项可抢占周期任务画 EDF 调度；项目验证记录和重跑都得到 12 格中忙 11 格。[Uppsala 课件](https://user.it.uu.se/~wangyi/courses/rts/dvp-rts-08/notes/Scheduling-periodic.pdf) · [TU Dresden 习题](https://os.inf.tu-dresden.de/Studium/DOS/SS2025/E02-Real-Time.pdf)

SimSo 的单处理器例子按绝对截止时间选就绪作业，还允许扩展调度器；Linux SCHED_DEADLINE 在 EDF 上加入 CBS。这里的仿真用于追问给定模型的服务与欠账。本次没有把它和内核追踪数据对照，也没有学生试用数据。[SimSo 单处理器 EDF](https://projects.laas.fr/simso/doc/write_scheduler.html) · [Linux 6.15 调度文档](https://www.kernel.org/doc/html/v6.15/scheduler/sched-deadline.html)

## 新构造、失败与恢复

在全新临时目录录入 H=13，各任务的 (C,T,D,priority,offset) 依次为 B=(3,4,5,1,0)、α=(2,6,3,2,1)、A=(2,5,4,0,1)、OUT=(600,1,1,0,13)。逐格参照先列举所有作业，再按固定键从有欠账的实例中选择，逐格扣减，无任何项目模块导入。真实 CLI 分别 run 并写入 edf.json/fp.json，再 compare、at、explain、jobs，参数及完整独立程序在同组运行日志。

- 时刻 1 首次分岔，EDF 选 α#1，FP 选 A#1。EDF 的 A#1 在 5 时仍欠 2 格，7 完成；FP 的 α#1 在 4 时欠 2 格，观察末仍未获服务。查询 explain 的 [1,4) 账单列 A#1 两格、B#1 一格，合计三格。
- 两策略均释放 9 个实例，恰于 H 启动的 OUT 为 0 个实例。at 13 只展示各实例的终点状态；replay --from 4 --to 4 有边界事件，没有正长度 CPU 片段。
- 将轨迹副本的一项 response 改成 999，replay 拒绝并退出 2。对 H=9 查询 t=10 也明确退出 2。把输入 horizon 改为布尔 false 后以旧轨迹为目标运行，退出 2 并保住旧文件原始字节。修正为 H=7 后重跑成功，并从同一路径重新打开轨迹。

结论限于有限窗口、两种策略及上述公开/合成任务；不支持从单次观察推导无限期可调度性或真实内核的预算行为。
