# 端口二重奏 · Port Duet

[本版交付状态与独立复验记录](RELEASE.md)

在一张可编辑的交互网上手选两个相连的主端口，看它们消失、留下的新节点和线如何接回原网。示例把 `(1 + 0) + (1 + 1)` 接成三只加法器。开始时有两个独立的活动对，第一步可以从任一侧开始，后续归约在同一个输出端汇合。最终 `@sum = 3`。

**批次** 20261202-4e21931763 · **项目** 20261202-4e21931763-P13 · **类别** G · 面向程序语言学习者的离线命令行解释器。运行目录即本目录，Python 3.10+ 标准库，实测 3.12.14。

## 先接手一张网

```sh
python -B duet.py inspect examples/arithmetic.rules.json examples/join.net.json
python -B duet.py run examples/arithmetic.rules.json examples/join.net.json --steps
python -B duet.py run examples/arithmetic.rules.json examples/join.net.json --pick right c --fuel 1 --save-net /tmp/duet-next.json --trace /tmp/duet-first.json
python -B duet.py inspect examples/arithmetic.rules.json /tmp/duet-next.json
python -B duet.py run examples/arithmetic.rules.json /tmp/duet-next.json --schedule last --steps
python -B duet.py replay /tmp/duet-first.json --steps
```

第一条列出 `a × left` 和 `c × right`。第三条选择后者，只走一步。结果为 `fuel`，后面列出仍可执行的对。把保存的网重新装入，可看见两只新节点，再继续到 `normal`。记录包含规则、初始网、每一步的可选对、选定对、删建节点、剪接线、闭合线圈变化、部件数、终网与 SHA-256 摘要。回放会重新执行，并逐项比对本地编辑和结果；能发现记录与实际运行不一致，不能鉴别记录作者。

[六步演示](evidence/demo.txt) · [完整可回放轨迹](evidence/join.replay.json) · [验收账本](REVIEW.md)

## 两种顺序会在哪一步重新汇合？

先选择同时启用的两对，只走两步。在算术例中，左右两臂消耗相同的四个实例，但新分配的节点名取决于执行顺序。检查器给出 10 个实例的一一对应，沿对应映射核对 10 根线，并固定输出 `@sum`。

```sh
python -B duet.py diamond examples/arithmetic.rules.json examples/join.net.json --pair a left --pair c right --certificate /tmp/duet-square.json
python -B duet.py check-diamond /tmp/duet-square.json
python -B duet.py diamond examples/splice.rules.json examples/crossed.net.json
```

最后一例的两对通过辅助端口交叉相连。第一步留下两个既有线圈，第二步将交叉部分收成第三个线圈；独立的自由线 `@left—@right` 始终保留。可把任意合法规则书和接线表传给同一命令，也可先保存某个运行中间态，从那里选择两对。

- `certified`（退出 0）表示这一个方块闭合。证书内含规则、初网、两条两步路径的中间网和终网，以及显式的节点双射。检查时逐步重新归约，随后验证未参与归约的实例保持原名、符号一致、每条线的两端及端口编号一致、具名边界及无端点环数一致。省略 `--pair` 时选择最先列出的两对。
- `inapplicable`（退出 3）表示没有两个指定且同时可用的不同活动对。`counterexample`（退出 4）表示实际局部归约中另一对消失，或两步残网的精确结构编码不同。这两种结果均保留已有证书文件。语法或证书校验错误退出 2。
- 证书覆盖给定网、两对和两步。检查较长运行或其他网需要新的证据。[可重开的算术交换证书](evidence/join.diamond.json) · [256 组自定义规则检验](evidence/v3.txt)

## 保存文件

输出路径必须与规则书、输入网和其他输出互异。程序检查解析后的路径和已有文件的设备号及 inode，可识别相对路径、符号链接和硬链接别名。指定已有普通文件会更新内容。所有输出先在各目标所在文件系统写完，再逐一替换；后一个替换报错时回退已完成的替换。在实测 Linux 环境，并发使用此 CLI 的写入者按固定顺序锁住目标目录。多个目标的重命名有先后，外部读者读取多个文件时可能看见过渡状态；进程被强杀或整机断电不在本次恢复保证内。[冲突、失败恢复和并发实测](evidence/v2.txt)

## 编写自己的符号、规则和网

规则文件含 `symbols` 和 `rules`。符号的整数元数只数辅助端口，每个实例另有唯一主端口 `.0`。辅助端口按 `.1`、`.2` 排序。`lhs` 指定相遇的两个符号，只有主端口相连才匹配；同一无序符号对只能定义一次。右侧通过 `@L1`、`@R1` 等引用左、右实例原辅助端口。每一个接口和右侧新节点的每一个端口必须出现恰好一次。同种符号的规则要求交换左右接口后右侧同构，避免实例名影响语义。

```json
{"symbols":{"Tie":1},"rules":[
  {"lhs":["Tie","Tie"],"nodes":{},"wires":[["@L1","@R1"]]}
]}
```

初始网用 `nodes` 指定实例名到符号的映射，`free` 声明具名端口，`wires` 中每项连接两个端口。名称由英文字母、下划线和数字组成，首字符不能是数字。`loops` 可省略，记录没有端点的独立闭合线圈。右侧同样可以显式产生线圈。下面的接线表把两个辅助端口直接相连。

```json
{"nodes":{"a":"Tie","b":"Tie"},"free":[],
 "wires":[["a.0","b.0"],["a.1","b.1"]]}
```

```sh
python -B duet.py run examples/splice.rules.json examples/closed.net.json --steps
python -B duet.py run examples/splice.rules.json examples/open.net.json --steps
python -B duet.py run examples/arithmetic.rules.json examples/copy-erase.net.json --steps
python -B duet.py run examples/spin.rules.json examples/spin.net.json --fuel 3 --steps
python -B duet.py replay evidence/join.replay.json
python -B verify.py
python -B verify_files.py
python -B verify_diamonds.py
```

第一个算例去掉两只 Tie，留下 1 个线圈；第二个保留自由边界，得到 `@x—@y`。复制与擦除算例在构造子上递归复制数 1，一份输出，另一份由 Erase 消耗，终网只留 S 与 Z。最后的 Tick 规则把相同活动对重新造出，任意有限燃料都会报告 `fuel`。非法端点或重复接线会提示行内端口，退出码 2；修改输入后可重新运行。

## 状态和核对方法

- `normal` 表示没有主端口对。若只剩缺少规则的主端口对，则显示 `stuck` 并列出它们。`fuel` 表示达预算时仍有可应用规则。命令成功返回这些语义状态时退出码都是 0。
- `--schedule first|last|random` 根据按实例名排序的活动表选取活动对；`--seed N` 固定随机调度。可重复提供 `--pick A B`，按指定顺序先执行，随后采用调度器。若剩余选择无法执行，命令会指明错误。
- 每个输出端沿主端口连接的 S/1 后继链读到 Z/0 时得到自然数；其他结构给出已读前缀及停止端口。网结构和线圈全部保留。
- 每一步将旧网接到待删节点的线和右侧的线合并。临时接口顶点的度都为 2，一个连通分量留下两个端点时重接，无端点时记一圈。两根平行边仍计入同一个闭合分量。
- 结构核对固定自由端名字、符号和端口次序。开放部件从最小边界名确定性遍历；闭合部件尝试每个根并保留最小编码，再排序各部件并加上线圈数。封闭大图最坏为平方级时间。逐步重建、验证接线及保存差分适合小型教学网。
- `verify.py` 用整数加法及成本 `a+1` 核对 0–8 的输入；遍历示例全部 30 条归约序列，用独立端点计数审计每一状态。在初态交换两个活动对可得到节点名不同的同构网。这个有限例子对用户提交的任意规则不作终止保证。

## 立项参照与差距

2026-12-02 实查了以下一手材料。项目代码、JSON 格式和样例自行实现。文献及实现仅作方法参照，无外部代码、插图或数据再分发。项目源码和自制样例采用 [MIT 许可](LICENSE)。

- Yves Lafont 在 1997 年论文 §1.1–1.2 描述有序辅助端口、自由端口和无端点环。项目将环作为一等计数，并检查同符号左右互换的结果。论文还涉及普适组合子和系统间翻译，本项目覆盖开放图执行和有限算例。[Interaction Combinators](https://chorasimilarity.wordpress.com/wp-content/uploads/2024/01/ic-lafont-1.pdf)
- Inpla 教程的规则语法区分左侧独立名字与整条规则的线性使用，并演示了一元数与加法。项目提供显式端点 JSON、输入校验和读数；Inpla 另外支持项语法、整数属性及条件规则。[Gentle introduction to Inpla](https://github.com/inpla/inpla/blob/main/Gentle_introduction_Inpla.md)
- HVM2 的 Syntax、Redex 与 Interactions 部分解释主端口如何形成局部归约。这里用可选活动表、调度轨迹和交换方块展示独立操作，HVM2 的并行内核、原子指针与吞吐优化超出这个解释器的范围。[HVM2 paper](https://github.com/HigherOrderCO/HVM2/blob/main/paper/HVM2.typst)
