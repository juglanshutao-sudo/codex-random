# 控制流铸印 · Phi Forge

把含变量重赋值、分支、循环的整数程序转换成静态单赋值（SSA）形式。编译器课程的学习者可以查看某个版本来自哪条边，修改生成文件，再用独立命令验证它。使用 Python 3.9+ 标准库，无需安装包或联网。

## 第一次运行

在本目录执行：

```sh
python3 -B forge.py compare examples/triangle.json 5
python3 -B forge.py analyze examples/triangle.json
python3 -B forge.py compile examples/triangle.json > triangle.ssa.json
python3 -B forge.py verify triangle.ssa.json
python3 -B forge.py run-ssa triangle.ssa.json 3 --trace
```

第一条让两个解释器分别计算 1 到 5 的和。两者返回 15，各访问 13 个基本块，路径相同。编译后的循环头有两个 φ。以求和变量为例，第一次从 `entry` 进入时读初值 `sum.0`，从 `body` 回来时读上轮更新的 `sum.2`，然后将本轮入口值命名为 `sum.1`。跟踪中的每组 `[来源, 整数值]` 都来自实际选中的前驱。[可重新加载的 SSA](evidence/triangle.ssa.json) · [n=3 的逐边记录](evidence/triangle-trace.json)

## 编写基本块

```json
{
  "kind": "mutable",
  "params": ["x"],
  "entry": "start",
  "blocks": {
    "start": {"code": [["twice", "mul", "x", 2]], "term": ["ret", "twice"]}
  }
}
```

- 基本块与变量各有自己的名字空间，名字使用 ASCII 字母、数字、下划线，首字符为字母或下划线。每条指令写为 `[目标, 操作, 操作数…]`。操作数为整数字面量或变量名；布尔字面量不属于输入类型。
- `mov` 接收一个值，`add sub mul lt eq` 各接收两个。比较产生 0 或 1；分支将任意非零整数视为真。加减乘使用 Python 整数语义。
- 终结指令为 `["jmp", 目标]`、`["br", 条件, 真目标, 假目标]` 或 `["ret", 值]`。两个分支指向同一块时共享同一个前驱值。所有声明块必须从入口经 CFG 边可达；需要跳回首段循环的程序先添加一条单独的入口跳转。
- 参数按声明顺序传入。两种执行命令都支持 `--fuel N`，按访问基本块的次数计数，默认 10000。耗尽时给出下一基本块并退出 2；格式、名字、作用域与文件读取错误也退出 2。成功退出 0。编译输出到标准输出，源文件可重复运行。恢复原始 SSA 可再次执行 `compile`。

## 看懂转换和诊断

`analyze` 给出每块的前驱、支配集合、直接支配点、支配边界与入口活跃变量。若所有从入口通往块 B 的路径都经过 A，A 支配 B。编译器用集合交的固定点求支配关系，在定义点的迭代支配边界放置 φ，并跳过入口处不活跃的变量。然后沿支配树维护版本栈。它也能指出去往 φ 的哪条入边可能缺值。

`verify` 从保存的 SSA 重新计算控制流，检查每个定义唯一、每个普通使用由更早的定义支配，并逐个前驱检查 φ 输入。验证通过只表明结构成立。修改两条都合法的常量仍可能改变数学结果，`compare` 因此对转换前后都执行了一遍；它比较返回值和完整路径。独立源解释器直接覆写变量，SSA 解释器在入块时同时提交所有 φ。

```sh
python3 -B forge.py compile examples/uninitialized.json
python3 -B forge.py run-ssa examples/parallel.ssa.json 2 7 1 --trace
```

第一条预期退出 2 并打印 `forge: edge no -> join: x may be uninitialized`。第二条返回 702，交换环中的两个 φ 同时读取上一轮的两个值。输入只取 JSON 数据，解释器不调用用户代码。

## 学习需求与参考比较

研究取样来自公开编译器教程、指令规范和原论文。学习任务为先预测循环头的输入值，再跟踪一次回边，并手工改坏一个 φ 输入，观察定位。设计依据是这些材料展示的具体操作和实现问题，尚无课堂观察或用户访谈。以下资料于 2026-12-01 核对。

| 资料 | 原作提供的内容 | 本项目中的学习动作 |
| --- | --- | --- |
| [Cytron 等的 SSA 论文](https://cs.brown.edu/research/pubs/techreports/reports/CS-91-21.html) | 用支配边界构造 SSA | 查看嵌套分支 `nested.json` 的 `inner` 和 `done` 两级汇合，并与迭代边界对应 |
| [LLVM LangRef 的 φ 指令](https://releases.llvm.org/18.1.7/docs/LangRef.html#phi-instruction) | 明确每个输入的前驱以及使用发生在边上 | 用 `verify` 看错边上的定义为何不可见，在 trace 看回边取值 |
| [Kaleidoscope 第 7 章](https://releases.llvm.org/18.1.1/docs/tutorial/MyFirstLanguageFrontend/LangImpl07.html) | 通过栈局部变量和 mem2reg 提升得到 φ | 直接从可变 CFG 出发，检查过程中的支配和活跃信息，核对高层执行轨迹 |

## 验收与边界

```sh
python3 -B experiments/phi_cycle.py
python3 -B test_forge.py
```

原始实验包含四轮交换反例。V1 包含 16 项自动检查，其中四族样例在 308 组参数上同时核对数学结果、源程序和 SSA，包括零次循环、取负数、嵌套汇合与多变量回边。另有真实自环、读写顺序、无用定义、丢失前驱、同块前向引用、重复名字和 CLI 往返。有限对拍仍可能漏掉其他 CFG。数据流求解面向小型教材示例，大图会占用更多内存；不支持内存别名、过程调用和异常边。[阶段记录](STAGES.md) · [V1 原始测试记录](evidence/v1-tests.txt)

编译器、样例、测试与实验数据均为本项目编写。唯一运行依赖为 Python（PSF License）；所引资料仅用于阅读，未分发第三方代码、LLVM 二进制或示例素材。

## 从 SSA 还原可执行的可变 CFG

循环头的 φ 会同时读取上轮的值。若循环头既可以继续又可以退出，直接把交换指令加在循环头末尾，退出时也会交换。样例 `critical_swap.ssa.json` 同时包含这两个问题。执行下面的命令可以先预测返回值，再逐边检查为什么会得到这个数。

```sh
python3 -B forge.py lower-plan examples/critical_swap.ssa.json
python3 -B forge.py lower examples/critical_swap.ssa.json > lowered.json
python3 -B forge.py lower-check examples/critical_swap.ssa.json 4 9 3 --trace
python3 -B forge.py compare lowered.json 4 9 3
```

`lower` 生成完整的普通整数 CFG。对单后继的前驱，拷贝可写在前驱末尾；对单前驱的后继，拷贝可写在后继开头。当两侧都有多条边，转换器插入专属基本块。具体到这份程序，新块 `edge_head_to_head` 只在回边上运行。退出边直接通往 `done`。输入 4、9、3 产生三次交换，两种形式都返回 904；原 SSA 访问 6 个块，转换后访问 9 个。去掉新插入的块，路径逐项吻合。[转换后的 CFG](evidence/critical-swap.mutable.json) · [逐边对照](evidence/critical-swap-trace.json)

`lower-plan` 输出每条有实际拷贝的边、放置位置、全部并行赋值以及顺序化的 `mov`。调度器先发出目的寄存器旧值已无人读取的拷贝，余下成环时显式保存旧值。在样例回边上，它先保存 `a__1`，随后把 `b__1` 写入 `a__1`，最后用保存值写回 `b__1`。输出命名保留 SSA 版本映射。当前实现没有寄存器分配或拷贝合并；保留额外临时量便于检查来源。并行拷贝串行化及其优化的研究背景见 Boissinot 等的第 IV 节 D。[实测拷贝计划](evidence/critical-swap-moves.json) · [Revisiting Out-of-SSA Translation](https://bernsteinbear.com/assets/img/boissinot-out-ssa.pdf#page=8)

`lower-check` 先执行已验证的 SSA，再让独立的可变解释器运行转换结果。对两边比较返回值、过滤新块后的逐块轨迹。其 `--fuel` 限制原始 SSA 的块访问数；每次跨边至多插入一个新块，因此转换后运行的上限取两倍。生成 CFG 可单独保存、修改、输入 `compile`，也可用 `compare` 再次编译并运行。

## 多入口循环和失败定位

```sh
python3 -B forge.py cycles examples/two_entries.json
python3 -B forge.py lower-check evidence/two_entries.ssa.json 1 4 --trace
python3 -B forge.py run-ssa evidence/two_entries.ssa.json 1 10 --fuel 2
python3 -B reviews/systems_probe.py
python3 -B -m unittest -v
```

`cycles` 枚举含环的极大强连通分量，显示每个分量外部的入口边以及入口块。A、B 互相跳转，外部入口可进入任意一个，因此形成双入口区域。它也识别自环。若想研究单入口大分量内部嵌套的循环，仍需进一步分解。双入口样例经过 SSA 消除后共拆 6 条关键边。输入 1、4 返回 33，代表 A、B、A、B 四次轮换。

上面的第三条命令预期退出 2。消息列出预算、下一基本块、包含下一跳的近期路径，以及重跑选项。提高预算可继续观察有界前缀；耗尽本身无法判断程序是否最终停止。若手工改坏 φ 的前驱集合，验证器列出缺少与多出的块名；若将某边输入改为仅在另一支定义的版本，错误包含定义位置与绕开定义的真实 CFG 路径。[独立审查](reviews/review_systems.md) · [审查探针复跑](evidence/v2-review-replay.txt) · [全部 27 项测试](evidence/v3-tests.txt)
