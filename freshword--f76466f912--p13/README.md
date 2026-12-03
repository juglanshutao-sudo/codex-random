# 新字见证 · Freshword

> V3 已通过独立终验。[评审与版本](../_lab/batches/20261202-f76466f912/reviews/P13/README.md) · [批次运行记录](../_lab/batches/20261202-f76466f912/clean-run/README.md) · [同批作品与启动命令](../_lab/batches/20261202-f76466f912/README.md)

两版协议都在第一次扫描时记住订单名。第二次扫描不同订单时，左版仍记住第一个名字，右版改记第二个。第三次扫描，左版接受「与第一个不同」，右版接受「与第二个相同」。只拿两张订单去测，所有会话的结果都一致。新字见证可以找出最短的例外，并证明更短会话都没有差别。

在本目录运行，使用 Python 3.10+ 标准库。两个命令行工具将 JSON 写到标准输出，证书有效或比较成功退出 0，错误退出 2。

```bash
python3 -B freshword.py compare examples/left.json examples/right.json > difference.json
python3 -B freshword.py replay examples/left.json examples/right.json difference.json
python3 -B check.py examples/left.json examples/right.json difference.json
python3 -B freshword.py replay examples/left.json examples/right.json examples/order-names.json
python3 -B freshword.py compare examples/left.json examples/renamed.json > equal.json
python3 -B check.py examples/left.json examples/renamed.json equal.json
python3 -B -m unittest -v
```

第一次比较会给出三次 scan，名字依次为 a、b、c。第三次的左侧寄存器是 a，走 other 接受；右侧寄存器是 b，也走 other，但拒绝。独立检查器报告 shortest_length 为 3。把右侧文件换成仅重命名状态的版本则获得一组封闭轨道。[实际反例](evidence/different.json) · [逐步回放](evidence/replay.json) · [等价证书](evidence/equivalent.json)

## 输入

每台机器包含标签数组 tags、初始状态 start、终态数组 accept，以及状态转移表 states。每个状态必须覆盖每个标签的 same、other 两个分支。每个分支写成 [后继状态, 动作]。动作 keep 保留寄存器，store 保存当前输入名字，clear 清空寄存器。空寄存器总走 other。两个输入文件必须声明相同的标签集合，标签与状态名均是非空字符串。会话表示为一组 [标签, 名字]，名字可以是任意非空 Unicode 字符串，按精确字符串相等比较。机器仅能观测当前寄存器，历史上出现过但已遗忘的名字和初次出现的名字处在同一类。

## 为什么三种名字够用

两个寄存器可处在五种关系中：皆空、仅左、仅右、同值、异值。每步最多记着两个值，当前输入要么等于其中一个，要么不同于两者。新名字落在第三类时，可以暂用三个代号中当前未被占用的一个。之后即使遗忘了某个名字，复用代号也保留每一步的相等判断。有限控制与寄存器的联合关系完全决定下一步可观察行为。广度优先首次遇到结果不同的轨道，就是无限名字域中的最短长度。

若机器分别有 m、n 个状态，搜索最多访问 5mn 个轨道，每个标签至多看三个代表。求解器给不同结果提供实际会话。检查器独立实现转移语义，在固定三名的具体状态图中排除所有更短词。对于等价证书，检查器核对初态、接受一致与全部后继闭包。两者复用输入格式校验。支持单寄存器、确定性、有限标签和终态接受。全局新鲜性、多寄存器、非确定性及字符排序不在当前语言内。

[立项与三份参照](docs/brief.md) · [演进与复现](docs/phases.md)

## 只准备几张订单能测出差异

测试者可以限定最多同时用到几种标识。profile 为一、二、三种名字分别导出最短区分词，或针对该预算的封闭等价证书。check 按各个预算分别核对证明，再由核验过的最短距离重算最优点。接受空词已产生差异时，最少名字与最少步数都为零。三个预算都等价时 optimum 为 null。

```bash
python3 -B freshword.py profile examples/tradeoff-left.json examples/tradeoff-right.json > tradeoff.json
python3 -B check.py examples/tradeoff-left.json examples/tradeoff-right.json tradeoff.json
```

在这对规则中，预留订单走 reserve，扫描订单走 scan。重复预留同一张订单四次即可触发差异。希望尽快发现回归时，扫描三张不同的订单只需三步。两种决策的代价如下。[完整证书](evidence/v3-tradeoff.json) · [独立核验](evidence/v3-check-tradeoff.json)

| 最多可用名字数 | 最少步数 | 一条触发路径 |
| --- | --- | --- |
| 1 | 4 | 对 a 做四次 reserve |
| 2 | 4 | 对 a 做四次 reserve |
| 3 | 3 | 依次对 a、b、c 做 scan |

原始 scan 示例还能证明两种名字下的所有长度都测不出差异。预算一与预算二的等价证明分别包含 3 与 5 个轨道，预算三最短为 3 步。[各预算证明](evidence/v3-three-names.json) · [核验输出](evidence/v3-check-three-names.json)

replay 读取裸数组时可以查看双方同判的会话。输入差异证书对象时会同时检查版本、字段、区分行为与该作用域内的最短性。要逐步回放 profile 的某个有差异的预算，可将 cases 中该预算的完整对象单独保存后交给 replay。无限域比较覆盖任意多个名字；有限预算比较还检查具体词使用的不同名字总数。
