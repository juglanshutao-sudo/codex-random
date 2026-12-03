# 首拍时钟 · Initial Clock

**交付 V3** · [已审源码 54b98c66](https://github.com/juglanshutao-sudo/codex-random/tree/54b98c66e088f80f2ee7daefad7420a43662ccf1/initial-clock--cc15d0bdd0--p14) · [p11 复验](../_lab/batches/20261202-cc15d0bdd0/reviews/P14/p11-final.md) · [批次展册](../_lab/batches/20261202-cc15d0bdd0/README.md)

遮住读数窗两拍，再打开。你会看见上一次**开窗**时的读数，还是上一**拍**的读数？首拍时钟是一个可编辑、可逐拍验证的 Lustre 微型解释器。它为同步数据流语言学习者显示输入、输出、局部量，以及每个 `pre` 表达式在本拍读出和写入的值。

负责人为本批 P14 项目负责人，批次 `20261202-cc15d0bdd0`，类型 G（语言系统）。运行环境为 Python 3.8 或更新版本，使用标准库。从本目录开始。

```bash
python3 clock.py demo
python3 clock.py check examples/pickup.lus
python3 clock.py run examples/pickup.lus --inputs examples/run.json --registers
python3 clock.py run examples/duet.lus --ticks 8 --json
python3 clock.py why examples/chain.lus --inputs examples/chain.json --stream y --at 1
python3 -B test_clock.py
python3 experiment.py
```

## 第一课 · 给上一拍取个名字

打开 `examples/pickup.lus`。小车的位置经过 8、13、21、34、55，操作者在第三和第五次采样时开窗。输出 `previous = position -> pre position` 在首拍取起点 8，之后取上一拍的位置。`movement = position - previous` 是有符号位移，`distance` 是从起点累计的有符号位移。车若倒退，这个数会下降。

| 拍 t | 位置 | 开窗 | 上一位置 | 单拍位移 | 累计位移 | 窗口读数 |
|---:|---:|:---:|---:|---:|---:|---:|
| 0 | 8 | 否 | 8 | 0 | 0 | -1 |
| 1 | 13 | 否 | 8 | 5 | 5 | -1 |
| 2 | 21 | 是 | 13 | 8 | 13 | 13 |
| 3 | 34 | 否 | 21 | 13 | 26 | -1 |
| 4 | 55 | 是 | 34 | 21 | 47 | 34 |

用第一条 `run` 命令查看寄存器。找 `pre@6:24`（源文件第 6 行第 24 列），在 t=1 它读 8、写 13。t=2 第一次开窗时就能读到 13。把轨迹的首个 `show` 改成 `true` 再运行，你会在 t=0 的 shown 列看到 `⊥[6:24]`。改写为 `shown = -1 -> (if show then pre position else -1);` 可明确指定首拍值。

## 第二课 · 两个声部同时换音

`examples/duet.lus` 令 alto 和 bass 在 t=0 分别唱 1 和 4。两条等式都在每个后继拍读取对方上拍的值。同拍结束时一起写回，逐拍结果为 (1,4)、(4,1)、(1,4)。第三路 `beat` 从 0 开始，每拍加 1。把 alto 与 bass 的等式互换行序，数值应保持一致。

从本目录执行以下两条命令。第一条展示先后顺序可以随首拍切换的例子。第二条有意返回 2 并给出 `4:15: later instantaneous cycle: alto reads bass reads alto`。删除两处延迟，t=0 仍有值，从 t=1 起，两边都要等对方本拍的输出。检查器在执行前给出环路径和闭环处的源码坐标。

```bash
python3 clock.py check examples/phases.lus
python3 clock.py check examples/cycle.lus
```

## 第三课 · 跟踪未定义值

`examples/holes.lus` 给出 `one = pre x` 和 `two = pre one`。运行下列命令。第一次 `two` 读取自身空寄存器，提示 4:9；第二次它读的是 one 上拍产生的空值，提示来源变成 3:9。t=2 恢复为第一个输入 2。

```bash
python3 clock.py run examples/holes.lus --inputs examples/holes.json --registers
```

练习：为什么 `90 -> (91 -> two)` 在 t=1 得不到 91？两个箭头共享 t=0 这个首拍。在 t=1，两个箭头都会走右支。若要前两拍分别给 90 和 91、再接入前两拍的 x，可将 guarded 的等式改成 `guarded = 90 -> pre (91 -> pre x);`。运行后应得到 90、91、2、5。

## 怎样写自己的节点

一个文件包含一个节点，形如 `node name(i:int; flag:bool) returns (a,b:int); var k:int; let … tel`。输入、输出和局部量有静态类型。每个输出和局部量恰有一条方程，允许前向引用。支持十进制整数、`true/false`、括号、`--` 行注释和下表。整数运算使用 Python 整数。标识符区分大小写。

| 由紧到松 | 含义 |
|---|---|
| `pre`、`not`、一元 `-` | 上拍、布尔取反、整数取负 |
| `*`，再 `+` 和 `-` | 整数算术 |
| `= <> < <= > >=` | 同类型比较；大小比较仅整数 |
| `and`，再 `or` | 严格布尔运算 |
| `->` | 初始化，右结合 |
| `if p then a else b` | 两分支同类型，else 读至本表达式结束；嵌套请用括号标界 |

所有流共享基础时钟。每拍先按静态顺序求所有方程，再用本拍结果同时更新所有寄存器。即使 `if` 没选中含 `pre` 的分支，寄存器仍会采样。未知条件产生未知值，已知条件仅传递被选分支的值。算术、布尔和比较会传递操作数中的全部未初始化来源。对 `if` 的即时依赖检查保守地纳入两个分支，对 `->` 的即时依赖按 t=0 和 t>0 分开分析。恒假分支里写自己仍可能触发静态环。数组、节点调用、浮点、采样时钟和自动机均在子集范围外。

**输入与输出。** `--inputs` 接受按时间顺序排列的 JSON 对象数组，每个对象恰好提供全部输入名，每个值为同类型的 JSON 整数或布尔。空轨迹合法。无输入节点可用 `--ticks N`。默认显示人读表格，`--json` 产出机器可读的 `inputs/outputs/locals`，`--registers` 加入 `cells`。未定义值使用 `{"undefined":["行:列"]}`。正常运行返回 0，`--strict` 遇公开输出未定义返回 1，语法、类型、环、输入或文件错误返回 2。机器一步只需保留每个 `pre` 的一个值；CLI 为排版和原子化输出而暂存所有行。

## 研究记录与验收

V0 先用五拍手算读数做风险实验。预期全时钟采样在两次开窗给 13、34，按可见性采样会给未定义、21。原型分别实现两种采样，断言通过并保留原始输入及输出。V0 待办是把“每处延迟都采样”推广到任意表达式与相互反馈。[风险实验](evidence/v0_probe.py) · [五拍结果](evidence/v0-result.json)

V1 实现源码到带位置的表达式、类型检查、首拍与后继拍的独立排序、双阶段寄存器更新和来源跟踪，提供正确与故障程序。先固定两组可反驳预测，再枚举 16 个四拍布尔窗口和 6 个方程排列。解释器分别有 16/16 与 6/6 符合手工下标公式；按开窗采样基线有 11/16 组偏差，就地写回基线有 6/6 组偏差。该结论仅覆盖协议所列程序。11 项回归检验覆盖类型、三节点环、嵌套延迟、输出协议等。可运行上面的 demo、测试和 experiment 复验。[预定协议](evidence/protocol.md) · [逐例原始结果](evidence/v1-experiment.json) · [验收输出](evidence/v1-tests.txt) · [完整演示](evidence/v1-demo.txt)

当前难点是“选中的值”与“每拍运行的寄存器”具有不同更新规则。可复现的边界是嵌套箭头和条件内部的延迟。V1 的未定义诊断列出源位置。当时若要回走中间的流和拍号，需要人工对照寄存器表。V3 加入了下述逐拍查询。

## 参照、差距与来源

参照在 2026-12-03 实读。以下只引用语义文档并链接原站。代码、例程、轨迹、实验与译述均在本项目编写，运行仅用 Python 标准库，未收录第三方文档、程序或媒体。

| 实读参照 | 具体观察 | 起点、已达到的行为与边界 |
|---|---|---|
| [Verimag · Lustre, the Core Language](https://www-verimag.univ-grenoble-alpes.fr/The-Lustre-Programming-Language-and.html) | 无序方程描述持续成立的输入输出关系，积分示例用自身上拍形成反馈。 | V0 只有一条延迟；V1 可乱序声明的多路反馈，三方程重排 6 次。仅运行一个基础时钟节点。 |
| [Jahier、Raymond、Halbwachs · Lustre V6 Reference Manual §1.2.1–2](https://laure.gonnord.org/pro/teaching/CS442/lv6-ref-man.pdf) | 手册用首值 nil 解释 pre，用分量序列解释箭头，并给出跨变量即时环。 | V0 硬编码首值；V1 用全局拍号选择箭头，环定位到源码引用，能保留首值空洞的来源。教学模式允许运行未初始化流。 |
| [Kind 2 · Interpreter](https://kind.cs.uiowa.edu/docs/main/user/advanced-features/interpreter/) | 每拍输入对象组成 JSON 数组，输出与局部值可一起查看。 | V0 固定数组；V1 接受自定义文件、保存 JSON 轨迹和前后寄存器。当前仅接受原生整数与布尔，小子集没有多节点或结构化数据。 |

## 文件导航

`clock.py` 为命令入口，`language.py` 定义语法、类型和调度，`machine.py` 可直接作为单步 API 使用。`examples/` 存放所有节点和输入轨迹，`test_clock.py` 是回归检验，`experiment.py` 实现独立基线和预定比较，`evidence/` 保存可重放记录。

## V2 · 读数列与单步记录

独立审查人 P11 在冻结的 V1 上复现了两处数据错位。我们先加入同样的反例，两项测试均失败。V2 按声明名为表格取值，并在完成输入校验后保存独立的标量字典。下面的轨迹每拍采用不同 JSON 键序，第一拍按 left、right、delta 显示 9、2、7，第二拍为 14、3、11。单步调用者可复用输入字典，首次输入 5 的记录在下次填入 99 后仍为 5。13 项测试通过。V2 留给下一阶段的问题是如何从指定流和拍号反向导航来源。[修复前双失败](evidence/v2-before.txt) · [修复后表格](evidence/v2-ordered.txt) · [回归结果](evidence/v2-tests.txt)

```bash
python3 clock.py run examples/ordered.lus --inputs examples/ordered.json
python3 -B test_clock.py
```

## V3 · 为什么这一拍取到了这个值？

`why` 接受任意已声明输入、输出或局部流的名字和从零开始的拍号。它执行到目标拍，沿实际读取的分支展开一个依赖图。跟随编号可以回到门信号、常数、源输入或尚无前拍的寄存器。同一个事实只列一次。操作旁的 `at 行:列` 定位对应表达式。

```bash
python3 clock.py why examples/chain.lus --inputs examples/chain.json --stream y --at 1
python3 clock.py why examples/chain.lus --inputs examples/chain.json --stream y --at 2 --json
python3 clock.py why examples/duet.lus --ticks 8 --stream alto --at 5
```

第一条复用独立评审人的两级延迟反例。观察 y@1 为 ⊥。gate@1 为真，所以 y@1 取 b@1。b 的 `pre` 定位在 5:7，它实际读了 a@0；a 的 `pre` 位于 4:7，首拍前还没有可以读取的 x。第二条查询中，从 y@2 依次可达 b@2、a@1 和输入 x@0=4。把目标改为 y@0，可见关窗时输出 -9，解释只出现条件和 else 分支。[未定义值查询](evidence/v3-undefined.txt) · [已定义值查询的 JSON](evidence/v3-defined.json)

JSON 的根事实编号在 `root`，`facts` 按编号列出名称、拍号、值、运算、源位置（输入除外）和带角色的依赖编号。对 `if` 检查条件和实际选中的分支，对未知条件只跟踪该条件。对 `pre` 回到上一拍求其完整子表达式，t=0 标记空寄存器。`->` 仅展开该拍所选侧。严格运算保留全部操作数，多次读取同一流都指向同一编号。程序已按节点原有静态约束通过编译，解释只描述这次运行。基础时钟中的因果图记录表达式实际取值所需的读取，并不对条件作反事实干预或计算最小原因集。

`causal.py` 按查询回放并暂存到目标拍，然后用队列展开可达事实，普通单步 API 保持有限寄存状态。对大拍号，回放前缀会消耗相应内存。回归测试覆盖未知条件、跨拍复合表达式、共享输入和 t=1100 的反馈路径。18 项测试通过，16 个窗口及 6 个方程重排的完整输出与 V1 记录逐字节一致。[测试输出](evidence/v3-tests.txt) · [五段完整演示](evidence/v3-demo.txt)
