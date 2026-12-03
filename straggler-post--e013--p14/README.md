# 逆邮时钟

一笔结算单先按 10 入账，随后收到一封虚拟时间更早的更正信。交易台、清算所和总账各撤销一次执行，最后把 17 入账。改变投递顺序可以让撤销信先到，观察它究竟会撤销哪一次发送。

## 运行与复验

在本目录使用 Python 3.10 或更新版本，无需安装包或启动服务。

```sh
python3 -B simulate.py examples/settlement.json --schedule examples/cascade.json
python3 -B simulate.py examples/settlement.json --schedule examples/anti-first.json
python3 -B simulate.py examples/suppress.json --schedule examples/suppress-order.json
python3 -B simulate.py examples/settlement.json --seed 31 --json
python3 -B -m unittest -v
```

第一条命令的完整实录在 [evidence/cascade.txt](evidence/cascade.txt)。第 9 步，三个进程都已算过 t=5，但网络还握着 t=3 的更正。GVT 为 3，此时只能回收 t=2 的开账历史。第 11–14 步依次撤回 t=5、6、7。结束时三处状态均为 17，五条提交记录与串行执行的事件、输入、执行前值及后值都相同。完整投递记录、GVT 取值依据和两套逐事件结果在 [evidence/cascade.json](evidence/cascade.json)。

第二条命令让旧反信先于旧正信到达，并在两者之间执行新版本，展示旧反信只撤销自己对应的发送。第三条命令让预留库存降到发货门槛以下，已经发出的装货指令被撤销，重放时没有替代指令。查看 [反信先到实录](evidence/anti-first.txt) 与 [停止发货实录](evidence/suppress.txt)。

## 为何做这件事

2026-12-03 查阅原论文和两种模拟器的资料。可以直接观察到，论文以消息队列说明回滚，ROSS 的模型开发者要处理前进、逆转与提交，GTW 用多种优化压缩取消和回收成本。由此推断的使用情境是离散事件模拟学习者需要复现一个具体投递次序，区分「暂时执行」和「最终提交」。未开展用户访谈。手工画队列容易漏掉重放后产生的新版本。这里选择一个能独立算出正确金额、能控制每步投递的整数模型，读者可以更换数值、调度和路由，再向串行事件堆核验。

**立项承诺与验收。** 输进去的是有界事件模型和可选投递脚本，交付的是可复现的执行、回滚、反消息和回收轨迹。验收覆盖跨三进程级联、正反两种先后、前置事件改变或抑制派生消息、同刻事件平局、在途消息约束安全提交、逐条串行等价。最大不确定性是多个在途版本同时使用同一逻辑事件名时会误撤重放。V0 用所有三信排列验证物理发送身份；V1 直接运行可编辑模型验证历史恢复和级联。

## 模型与调度约定

- 顶层字段为 `horizon`、`initial`、`rules`、`roots`。名称由字母开头，随后可用 ASCII 字母、数字、下划线和短横线，总长至多 32。逻辑进程与规则各 1–32 个，根事件 0–64 个，时间为从 0 到 `horizon` 的整数，终点最多 128。
- 每个进程保存一个整数。根事件指定唯一 `id`、时间 `t`、目标 `to`、规则 `kind` 和整数 `value`。初值、外部输入和阈值允许 −10000 至 10000。事件规则的 `op` 可选 `set` 或 `add`。运算使用 Python 整数。
- 可选 `send` 声明目标 `to`、子规则 `kind`、正整数 `delay`（1–128）、`value`（`state` 为更新后状态，`input` 为原输入）。可选 `at_least` 在更新后状态达到阈值时才发。子事件时间超过终点即截断。每个事件最多生成一个子事件，允许跨进程或自发。
- 逻辑 ID 由根名和每代追加的 `/0` 组成。串行执行按 `(时间, 逻辑 ID)` 排序。每次真实发送再领一个全局递增的 token，反信精确引用旧 token。暂时并存的同一逻辑 ID 以 token 升序执行。稳定提交记录只保留逻辑身份。
- 脚本是命令数组。`["deliver","+quote"]` 投递网络中最早发送的同名正信，减号投递反信；`["deliver","+quote/0#4"]` 精确指定发送实例。`["run","desk"]` 执行该进程已收队列里最早的事件，`["gvt"]` 立即收集。命令必须可执行，否则退出码为 2。脚本结束后自动排空，默认先投递 FIFO 网络再按模型声明顺序运行进程，`--seed N` 在所有可执行操作中抽样。自动排空每五个累计步骤尝试回收，静止时再次收集。
- 不同调度可能多次执行同一事件。默认步数预算为 100000，可用 `--limit` 调整。如触发预算，本次运行以 2 退出。串行差异以 1 退出，完全匹配以 0 退出。完整 JSON 的 `trace` 是观测顺序，`optimistic.events` 是提交顺序，`serial.events` 是预言机的执行顺序。

## 回滚、提交与核对

`warp.py` 维护每个逻辑进程的待执行表、已执行历史、待配对反消息。遇到迟到输入，恢复该位置以前的状态，把后续已执行输入放回队列，对撤销执行发出的子信逐一发反信。反信遇上已执行的输入还会向下游传播；遇上未执行的正信直接湮灭；先到的反信在接收端暂存。队列中的其他输入保留重放资格。

GVT 在单个操作完成后的全局一致切面取样，以网络所有正反信、所有进程待执行信和待配对反信的最早时间为界。此时没有正在执行的事件，空项取无穷；正延迟规则和封闭根输入保证未来不能生成更早的工作。只释放 `t < GVT` 的历史和子信引用，同一时刻的所有平局仍可重排。全局静止后提交剩余记录。JSON 中的无穷显示为 `null`。观测轨迹与最终提交记录作为产物单独保留，运行内存还需容纳这些日志。

`model.py` 中的串行预言机使用独立的全局最小堆，和乐观引擎共用纯规则解释器。为检查共用规则可能造成的同源错误，测试另外写明结算案例的五行已知答案、库存抑制分支的零发货、同刻覆盖及自环终点。这个单解释器进程模拟可重排投递，没有物理并行计时，无法据此推断多机加速。

## 参照与取舍

三份资料于 2026-12-03 由网页检索定位后实际打开阅读，来源均用于算法对照。

| 资料与查阅位置 | 对照能力 | 本实现的选择与差距 |
|---|---|---|
| David Jefferson，《Virtual Time》，1985，原文第 4 节，[PDF](https://worrydream.com/refs/Jefferson_1985_-_Virtual_Time.pdf) | 逻辑进程回滚、反信与虚时提交 | 保留可见的显式反消息和恢复前状态；事件、路由和输入语言有界。 |
| ROSS 官方 [LP Type Callbacks](https://ross-org.github.io/model-dev/lp-type-callbacks.html)，阅读 Forward、Reverse、Commit handler | 模型可逆更新，GVT 越过后提交 | 采用前值快照恢复整数和严格小于边界的提交；缺少 ROSS 的模型回调与 MPI 运行时。 |
| Georgia Tech PADS 项目 [GTW 介绍](https://sites.cc.gatech.edu/computing/pads/tech-parallel-gtw.html)，阅读 optimizations 与 publications | 直接取消、快速 GVT、在线化石回收 | 提供可单步重排的显式网络和安全回收；集中式切面扫描限制规模，无法评价其分布式 GVT 成本。 |

本目录实现、教程案例和样本调度均为本批原创，按 [MIT](LICENSE) 提供。外部论文及参考站点保有各自权利，未分发其程序或数据。依赖仅为 Python 标准库；开发核验使用 Python、unittest 和网页阅读。

## 阶段记录

| 阶段 | 实际变化与验证 | 边界 |
|---|---|---|
| V0 识别风险 | `python3 -B evidence/v0_probe.py` 对旧正、旧反、新正共 6 种次序实测，稳定值均为 17；在途 3 使历史 2 可回收、5 和 6 需保留。[原始结果](evidence/v0.json) | 微型实验只覆盖投递身份和冻结边界。 |
| V1 端到端 | 新增 `model.py`、`warp.py`、`simulate.py`、三个示范调度、已知答案与随机差分。上方 3 条演示命令实际运行。`python3 -B -m unittest -v` 通过 8 项，包含 16 个生成模型各 64 种投递顺序。[测试输出](evidence/tests.txt) | 只支持封闭输入、确定性单子信规则。调度组合测试属于有界抽样。 |

负责人 `/root/p14`。批次目录 `straggler-post--e013--p14/`。

## V2 · 编辑错误能定位到哪一封信

独立初审的两个输入均已复现。基线把重复的 `op` 解释为最后一次赋值，两套执行器报告一致却算出了 14；失败的第二次投递只报信件不存在。修订后的 JSON 读取器在创建字典前逐项核对键名，模型任何层级的重复定义均以 2 退出。失败的脚本项现在打印从 1 起的序号、原命令和当时网络中的带符号版本。自动排空超预算与用户脚本超预算有不同上下文。

```sh
python3 -B evidence/check_inputs.py | diff -u evidence/v2-after.txt -
python3 -B -m unittest -v
```

同一回放器生成三种重复键、合法对照、首项/第三项故障、两处预算和反信先行九项输入。复验时三种重复键分别报出 `op`、`r`、`p`；无重复的模型提交 9。第 1 项失败时在途为 `+x#1`，第 3 项失败时网络已清空。合法反信先行的终值仍均为 17，依次回收于 6 和静止。详见[修订前](evidence/v2-before.txt)、[修订后](evidence/v2-after.txt)、[原测试复跑](evidence/v2-tests.txt)和[V2 核心文件指纹](evidence/v2-core.sha256)。诊断定位到重复键名，同名字段分布于不同对象时允许重复使用。

## V3 · 在途时直接撤销能省几次投递

GTW 的共享内存实现把直接取消列为优化。对照这项能力，本项目增加 `--cancellation direct`。默认的 `messages` 保留了逐封投递、反信先行与湮灭的既有语义。在直接撤销模式下，若待取消的正信仍在公共网络或接收端待执行表，发送方可按物理 token 删除该实例；若接收方已执行，则发送反信，由接收方正常回滚并逐级处理后代。保序哈希表允许按符号与 token 查找在途项。显式调度若要求投递一个已直接移除的版本，会得到 V2 的位置诊断。[GTW 项目介绍](https://sites.cc.gatech.edu/computing/pads/tech-parallel-gtw.html)

```sh
python3 -B simulate.py examples/settlement.json --schedule examples/queued.json --cancellation direct
python3 -B simulate.py examples/settlement.json --schedule examples/queued.json --cancellation messages
python3 -B evidence/compare_cancel.py | diff -u evidence/v3-comparison.json -
python3 -B -m unittest -v
```

同一结算输入中，将更正信放在旧结算的四个不同位置。每行两种模式使用相同脚本，并以相同的自动 FIFO 策略排空。计数包含正信与反信的实际投递；直接移除单独写入 `direct-cancel`。八次执行均提交相同的五行，三个终值均为 17。

| 更正发生时旧结算的位置 | 显式投递次数 | 直接模式投递次数 | 显式反信数 → 直接模式反信数 |
|---|---:|---:|---:|
| 清算正信尚在网络 | 7 | 5 | 1 → 0 |
| 清算正信已收，等待执行 | 7 | 6 | 1 → 0 |
| 已执行清算，总账正信仍在网络；先投递清算反信 | 9 | 7 | 2 → 1 |
| 清算和总账均已执行 | 9 | 9 | 2 → 2 |

[同脚本逐项数据](evidence/v3-comparison.json) · [直接撤销实录](evidence/v3-direct.txt) · [显式反信实录](evidence/v3-messages.txt) · [十项测试输出](evidence/v3-tests.txt)

新增测试还用直接模式在两份模型上各跑 128 个种子，核对串行状态、全部提交事件、最终网络与每个进程的待执行队列、历史及反信。原级联演示的默认模式完整 JSON 逐字节复验一致。直接模式依赖共享地址空间，以投递工作量计量；本实验没有度量实际运行时延或跨机器通信性能。
