# 续算剧场 · Resumption Room

在代数效应课上，给同一个暂停的加法送入 2 和 3，两次分别得到多少？这里的两个处理器都会改写返回值。在终端运行同一段程序，可以定位哪一次恢复得到了 1112，哪一次得到了 1113，以及两次调用为何共用一个捕获编号。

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
* **深化方向** 对带效应的组合程序建立独立请求树解释器，系统生成可复验的嵌套、转发和多次恢复例子。V1 的随机交叉检查仅覆盖纯表达式。

## 所读参照与实现取舍

2026-12-02 阅读以下材料。本项目的实现和输入均为本批原创，仅链接资料。

* Pretnar《An Introduction to Algebraic Effects and Handlers》图 7，等式 10–12 分别规定正常返回、匹配操作、未匹配操作。未匹配操作的后续计算再次包在 handler 内，直接决定了转发案例的两个加数。这里把规则编译成可见帧，未实现论文中的一般函数和值类型。[论文](https://www.eff-lang.org/handlers-tutorial.pdf#page=12)
* Effekt 语言导览 “Effects” 用抛出、生成器和 backtracking 对照零次、一次、多次恢复。教学样例沿用这三个问题，省略可变状态与块能力，按照动态处理器栈查找操作。[Effekt 导览](https://effekt-lang.org/tour/effects)
* OCaml 5.3 手册的 deep handler、linear continuations 与 scheduler 小节展示了恢复点和处理器的关系以及排队的挂起计算。此处的每次恢复记录动态调用编号，保存的帧可重复使用；因此 OCaml 的一次性续延不能作为重复恢复的答案判定器。实现只服务于小程序语义观察。[OCaml 手册](https://ocaml.org/manual/5.3/effects.html)
