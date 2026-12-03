# 续算剧场 · Resumption Room

在代数效应课上，给同一个暂停的加法送入 2 和 3，两次分别得到多少？这里的两个处理器都会改写返回值。在终端运行同一段程序，可以定位哪一次恢复得到了 1112，哪一次得到了 1113，以及两次调用为何共用一个捕获编号。

## V5 入口

在此目录执行以下命令。前两条观察教学案例，第三条核对回归，最后两条用第二种语义模型对照抽象机。

```sh
python3 -B room.py examples/forward.json
python3 -B room.py examples/replayed-reply.json
python3 -B verify.py
python3 -B compare.py --file examples/replayed-reply.json
python3 -B compare.py --seed 20261203 --count 512
```

第二个案例提出一个不同的问题：**同一次调用可以回到调用者几次？** 内层调用 1 读到 10，准备加上 b 的结果。外层捕获 b 时把内层调用的返程帧也收入续延。外层调用 2 和调用 3 各重放一次这段返程，所以调用 1 先在调用 2 内返回 11，又在调用 3 内返回 12，最外层得到 23。文本输出在每条内层 reply 后标出外层调用号；JSON 的 `enclosing_calls` 按最外至最内顺序列出仍在栈中的回复边界，空数组表示根分支。归属按回复发生时的上下文确定；单凭调用号无法区分这两份答案。

## 五分钟演示

进入本项目目录，使用 Python 3.10+。全程离线，只依赖标准库。

```sh
python3 room.py examples/forward.json
python3 room.py examples/forward.json --json
python3 room.py examples/discard.json
python3 room.py examples/once.json
python3 room.py examples/deep.json
python3 room.py examples/unhandled.json
```

最后一条有意演示运行时错误，退出码为 1，错误位置为 `/let/2/add/1`。成功退出码为 0，CLI 参数错误为 2。文件名 `-` 读取标准输入。可修改 `forward.json` 内层 return 中的 100 为 0，再次运行应得 2025。要逐次缩短计算，把 `--steps 48` 加到原始 forward 命令上，能看到已发生的事件和下一步用尽预算的位置。

## 读懂一个捕获

`forward.json` 的 body 是 `10 + perform pick(2)`。从暂停点向外遇到待加的 10、内层返回时待加的 100、外层返回时待加的 1000。内层的操作表为空，匹配的是外层。恢复边界包含这两个处理器。外层 pick 子句先调用 k(2)，得到 1112；再调用 k(3)，得到 1113；两者相加得 **2225**。子句的和直接返回调用者。外层返回子句已在每次恢复时各运行一次。

输出的 capture 表示截取了一个栈段，frames 按下一步先执行者在前排列。resume 行的 k1.2 表示本次运行的第 2 次调用，目标是第 1 次捕获。reply 记录这次恢复回到调用者时的值。若外层操作中止计算，有的调用可以没有 reply。source 与 handler 都是原始语法树的 JSON Pointer，空串在文本中显示为 <root>。两个相同的源码位置可有不同的动态捕获编号。

## 写一个程序

| 形式 | 求值规则 |
|---|---|
| 整数、`{"var":"x"}` | 整数和词法变量 |
| `{"add":[a,b]}` | 从左到右求两个整数之和 |
| `{"let":["x",a,b]}` | 在原环境求 a，将 x 绑定到结果后求 b |
| `{"perform":["op",e]}` | 求出参数后，向外寻找最近安装、声明 op 的处理器 |
| `{"handle":e,"return":["x",r],"ops":{"op":["p","k",c]}}` | 正常返回把值绑定到 x 后求 r。截获 op 则将参数绑定到 p、捕获绑定到 k 后求 c |
| `{"resume":["k",e]}` | 从词法环境取 k，再求 e，复制保存的帧到调用者上方，将 e 的值送回暂停点 |

处理器的 r 与 c 都在其安装位置的词法环境中执行，且当前处理器已卸载。重新进入 k 会重装匹配边界和经过的全部内层处理器。ops 可为空。名称为 ASCII 标识符，参数和恢复绑定名需不同。语言只有整数作为普通值，k 只能由 resume 使用。无函数、可变堆、并发或类型推断。输入最大 1 MiB，表达式深度上限 128，整数上限 4096 比特，默认预算为 20000 次机器转换。捕获时按栈深度复制帧引用。预算计数衡量语义步骤，不代表耗时上限。

## 阶段与证据

* **V0** 首先检验穿过空处理器后，返回子句能否保留。失败判据为任一分支与手算 1112、1113 不同，或最终合计不等于 2225。`python3 v0/probe.py` 以请求树与函数组合构造单个探针。实际记录见 `evidence/v0.txt`。这一步验证转发规则，尚不能读源码和定位故障。
* **V1** `room.py` 实施显式求值栈，对整个 AST 做形状检查；捕获使用不可变的帧元组，环境扩展产生新映射。教员能改源码、运行、按路径找到捕获与两次局部答案。`PYTHONDONTWRITEBYTECODE=1 python3 verify.py`，四个手算样例、作用域与边界、六个定位错误、精确预算、256 个纯项对照和四个 CLI 检查通过。原始输出见 `evidence/v1-check.txt` 与 `evidence/v1-forward.{txt,json}`。
* **V2** 根据独立评审 F 的两个反例，在原 V1 复现“同一调用的两条回复没有分支归属”和“操作名定位仅到 /ops”。前后轨迹在 `evidence/v{1,2}-replayed-reply.txt`，诊断在 `evidence/v{1,2}-invalid-operation.json`。前后都用 52 步算得 23，V2 为两条回复分别记录调用 2、3，对 `bad/name` 的诊断精确到 `/ops/bad~1name`。执行 `python3 -B verify.py` 验证转义斜杠、波浪线、空键和三种分支归属。`evidence/v2-source.sha256` 绑定这一阶段的机器、检查和两份输入。
* **V3** V1 对 256 个纯项做自动交叉检查；现在另有可运行的请求树语义 `request_tree.py` 与差分入口 `compare.py`。参考解释器直接遍历 JSON，将未匹配操作表示为“操作、参数、位置、后续函数”。函数组合传播请求，每次恢复重新折叠同一个子树。实现独立于 VM 的解析、栈和调度器。每个例子逐项比较最终整数或错误种类/位置，以及有序语义事件的种类、源码位置、处理器位置、捕获号、调用号和值。参考模型不产生 VM 帧或分支栈；这两个实现细节由手算反例另外验证。
* 固定种子 20261203 的 512 项中，376 项得值，136 项产生错误，15 项重放同一调用的返程。第二个种子 179003 的 1024 项中，745 项得值，279 项产生错误，9 项重放返程。合计 1536 项、两个种子均为零差异。两次总数及事件原始统计在 `evidence/v3-differential.txt`。这批生成式检查涵盖有界的作用域、转发、重入、变换正常返回、零至多次恢复和操作逃逸；不覆盖所有程序，预算、输入语法和整数溢出须用机器自身验证。

* **V4** F 的文件边界复验发现，差分入口以默认 JSON 解码读取时会保留重复键的最后一个值。旧版对 `examples/duplicate.json` 报告两种语义同意 7，主解释器同时报告输入错误。现在两种 CLI 共用有界二进制读取和严格 JSON 解码，均在求值前拒绝重复键。对象各自限定键的唯一性，转义后的同名键也会被检测。入口同时拒绝尾随数据、非法编码、非标准数字常量和超过 1 MiB 的文件。运行 `python3 -B compare.py --file examples/duplicate.json` 可见 duplicate JSON member 'add'，退出码 1。两种 CLI 的九组文件边界回归和 1536 项语义对照通过。原始记录见 `evidence/v3-duplicate.txt`、`evidence/v4-duplicate.txt` 与 `evidence/v4-check.txt`。

* **V5** F 找到一个默认 Python 递归栈无法承受的恢复链。种子 455191、索引 329 在旧版参考解释器触发 RecursionError，机器完成了 29438 步。现在参考模型将函数调用及其后续工作延迟至显式工作表处理，保留请求树的传播与折叠语义。原例在默认资源下比较通过，整数为 −71936，有序事件 10840 个。该种子的前 330 项全部完成比对。旧版复现见 `evidence/v4-long-case.txt`，新版输出见 `evidence/v5-replay.txt`。

### 长恢复链与工作上限

```sh
python3 -B compare.py --seed 455191 --count 330
python3 -B compare.py --seed 455191 --case 329 | python3 -B compare.py --file -
python3 -B compare.py --seed 455191 --count 8 --tree-steps 100
```

最后一条演示超限行为，退出码为 1。每个案例有独立的参考模型工作预算，默认 200 万次调度，与机器的十万次比较预算分别计数。调度一步执行一次挂起调用、安装或消耗一层后续工作、或交付结果。超限时列出种子、零起算索引及上限，并继续检查后面的案例。此处索引 4、5 超限，最终 6 项已比对，2 项未比对。用 `--case 4` 导出源码再传入 `--file - --tree-steps 100` 可重放单个超限。汇总的 compared 含已取得双方结果的案例，mismatches 是其中的差异数。任一差异或未比对都会令批次返回 1。

## 复现一个生成项

```sh
python3 -B compare.py --seed 179003 --count 1024
python3 -B compare.py --seed 20261203 --case 37 > /tmp/resumption-room-case37.json
python3 -B compare.py --file /tmp/resumption-room-case37.json
python3 -B room.py /tmp/resumption-room-case37.json --json
```

索引直接决定源码，调大总数仍能复现同一项。第 37 项的完整实跑轨迹在 `evidence/v3-case37.json`，结果为 -27。给 `compare.py --file` 一个自写、结构良好的小程序即可检查它的语义。请求树以显式工作表驱动，适用于给定工作预算内的输入。

## 所读参照与实现取舍

2026-12-02 阅读以下材料。本项目的实现和输入均为本批原创，仅链接资料。

* Pretnar《An Introduction to Algebraic Effects and Handlers》图 7，等式 10–12 分别规定正常返回、匹配操作、未匹配操作。未匹配操作的后续计算再次包在 handler 内，直接决定了转发案例的两个加数。这里把规则编译成可见帧，未实现论文中的一般函数和值类型。[论文](https://www.eff-lang.org/handlers-tutorial.pdf#page=12)
* Effekt 语言导览 “Effects” 用抛出、生成器和 backtracking 对照零次、一次、多次恢复。教学样例沿用这三个问题，省略可变状态与块能力，按照动态处理器栈查找操作。[Effekt 导览](https://effekt-lang.org/tour/effects)
* OCaml 5.3 手册的 deep handler、linear continuations 与 scheduler 小节展示了恢复点和处理器的关系以及排队的挂起计算。此处的每次恢复记录动态调用编号，保存的帧可重复使用；因此 OCaml 的一次性续延不能作为重复恢复的答案判定器。实现只服务于小程序语义观察。[OCaml 手册](https://ocaml.org/manual/5.3/effects.html)

[独立评审和终验记录](REVIEW.md)
