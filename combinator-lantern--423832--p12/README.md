# Combinator Lantern

用同一个 SKI 表达式比较两种归约顺序。每步显示规则、选中的子式、树路径和完整结果。程序还会把可复核的有限轨迹保存为 JSON，供同学在另一台机器上逐步回放。Python 3.10+，仅用标准库。负责人 /root/p12。

## 两分钟实验

在本目录运行下列命令。

```sh
python lantern.py compare 'K a (S I I (S I I))'
python lantern.py trace 'S x y (a b c)' --nodes 11
python lantern.py check examples/discard.json --replay
python lantern.py trace 'S K K (K a b)' --certificate /tmp/lantern.json
python lantern.py check /tmp/lantern.json
python -B -m unittest discover -s tests -v
```

设 D = S I I。输入使用展开式；D 只是本段中的简写。K a (D D) 在最左最外策略下一步就得到 a。最左最内策略先尝试求出右边的 D D；S 复制实参，两次 I 还原出原式，故这条确定性策略会重复。读第一步的 R，再读 RL 与 RR，可看出这两次 I 分别处理哪一份实参。[实测输出](evidence/demo.txt) · [可回放证书](examples/discard.json)

## 读懂程序和推导

- S、K、I 是规则头，a 至 z 是单字符惰性常量。连续字符表示依次应用。abc 是 (a b) c；a (b c) 指向另一棵树。可任意加入空白和分组括号。
- I x → x；K x y → x；S x y z → x z (y z)。路径从整棵应用树的根开始，L 沿函数侧、R 沿参数侧，root 是整棵树。饱和后的额外参数保存在外层上下文。
- normal 采用最左最外，applicative 采用最左最内。两者都在自由常量的参数内部继续归约，直至整棵树没有可归约子式。
- step-limit 表示仍有下一步，预算已到。node-limit 报出下一项所需的精确展开节点数并保留当前项。cycle 提供同一确定策略下重复的确切状态序号。一般发散不可判定，步数用尽不能推出发散。
- 初始表达式最多 32,768 个字符；展开树最多 8,191 个节点；最多 2,048 个已接受步骤。默认预算是 1,023 节点、64 步。每个原子和每个应用各算一个节点。输入超过节点预算会在第一步前报错。
- CLI 正常完成、报告周期或达到用户的预算时退出 0，输入或证书错误退出 2。调用者可读取证书的 stop.kind 区分结论。

## 复核机制

ski.py 将应用树编码为前缀串，点表示二元应用，字符表示叶子；按子树终点和开始位置选择红项。S 复制前先计算完整输出尺寸。checker.py 独立解析前缀串为树，按前序或后序遍历，通过树模式匹配选规则、重建上下文，并检查每一步、预算、重复项和最终项。证书的 initial 是待证命题中的初始项，证书不提供作者认证。时间约为步数乘最大项长，重复检测需要保存遇到的项；这是供小程序学习的显式树归约器。

## 参照与验收

| 已查阅资料 | 对应设计与差距 |
| --- | --- |
| [Stanford Encyclopedia of Philosophy, Combinatory Logic §2](https://plato.stanford.edu/entries/logic-combinatory/) | 采用文中的 S、K 局部规则及对上下文归约的定义。Lantern 另设原语 I 方便逐步教学。 |
| [Ben Lynn, Combinatory Logic](https://crypto.stanford.edu/~blynn/lambda/cl.html) | 查阅页面中的归约源码，区分头部求值与完整正规形。这里展示树路径和可移交轨迹；未实现其 λ 抽象转换。 |
| [M. Bendkowski, Normal-order reduction grammars](https://doi.org/10.1017/S0956796816000332) | 查阅论文摘要与导论，以最左最外对可正规化项的保证解释与最左最内策略的区别。未实现论文的文法枚举算法。 |

验收样例包括过饱和与欠饱和、开放项、复制产生的节点上限、最左最内循环见证、两种策略的有限轨迹独立回放与篡改拒绝。V0 小实验通过独立的元组归约器验证上述三步循环。[实验程序](evidence/probe.py) · [输出](evidence/v0.txt) · [回归测试](tests/test_lantern.py)

## 检查收到的证书

发送者提供了起始项和轨迹；读者可给出自己要核实的原题。例如：

```sh
python lantern.py check examples/discard.json --expect 'K a (S I I (S I I))' --replay
```

检查器拒绝所有层级重复的 JSON 字段名。先检查终点、停止原因和整条轨迹，再打印已核实的回放，错误证书没有部分成功输出。括号与空白可不同，起始树必须和指定的原题相同。

## 跟踪被复制的实参

```sh
python lantern.py trace 'S K K x' --watch R
python lantern.py check examples/discard.json --watch RR
```

第一条将最初的 x 标在 R。执行 S 后，标记出现在 LR 和 RR；随后 K 舍弃右边的副本，左边的副本移到 root。即使多个节点拼写完全相同，也只追踪所选节点的后继。新构造的应用节点和被消耗的规则骨架没有共同标记；红项之外的上下文节点保留标记。输出最多显示八条后继路径，超过时给出总数。

第二条先完整复核证书，再回放同一算例。第 3 步虽然回到相同的无标记语法树，最初位于 RR 的 S I I 此时已有 RL 与 RR 两个后继。这区分了“树形重复”和“历史来源相同”。复核器证实轨迹与停止原因；跟踪位置是回放时按规则推出的教学注释。[实测输出](evidence/lineage.txt)

## 迭代实录

| 阶段 | 可复验的结果 |
| --- | --- |
| V0 | 独立小型模型发现并确认 K 丢弃循环参数的三步反例。 |
| V1 | 解析、完整的两种策略、精确节点预算、循环检测与独立轨迹证书实现。7 项测试和 800 条随机轨迹通过。 |
| V2 | 外审发现重复 JSON 字段导致证书解释不一致，复现后修复。增加原题绑定和先验证后回放。8 项测试通过。 |
| V3 | 新增原始节点后继追踪，覆盖一变多、多变一、规则骨架消耗与循环时来源改变。使用独立标记树对照，对 150 个固定种子程序、两种策略逐步核对每个初始节点的所有后继。[最终测试](evidence/v3-tests.txt) |
