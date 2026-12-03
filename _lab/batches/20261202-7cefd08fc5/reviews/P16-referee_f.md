# P16 寄存器移时独立评审

评审 ID 为 referee_f，角色为普通项目独立评审。被审版本为 V1，提交 `dd296fae`。这是纯 CLI。检查 retimer.py 的路径表、差分约束、势、新线权和负环回溯，逐个重开用例导出的 JSON。

## 自构边界电路

保存以下模型为 parallel.json。A 与 B 间有两条不同寄存器数的平行边，Z 自身有寄存器反馈且与其他运算断开。

```json
{"vertices":{"A":"1.25","B":2,"C":1,"Z":"1.000001"},"edges":[{"id":"ab0","from":"A","to":"B","registers":0},{"id":"ab1","from":"A","to":"B","registers":1},{"id":"bc","from":"B","to":"C","registers":0},{"id":"ca","from":"C","to":"A","registers":2},{"id":"zz","from":"Z","to":"Z","registers":1}],"target":"2.25"}
```

```sh
python -B retimer.py parallel.json --target 2.250001
python -B retimer.py parallel.json --target 2.25 > /tmp/retimer-feasible.json
python -B retimer.py parallel.json --target 2.249999 > /tmp/retimer-negative.json
python -B retimer.py parallel.json --target 1.5
python -m json.tool /tmp/retimer-negative.json
python -B verify.py --seed 107 --graphs 60 --raw /tmp/retimer-107.jsonl
```

逐线非负可得 0 ≤ r(B) ≤ r(C) ≤ 2，其中 r(A) 归零，独立自环的势不会改变线权。我用 Fraction 穷尽六种可行分配并枚举无寄存器简单路径，最小周期为 9/4。两个大于或等于该值的目标都可行，返回新线权依次为 1、2、1、0、1，关键路径 C→A 为 2.25，独立反馈计数仍为 1。

2.249999 返回三条约束，A→C 界 1 由 ca 原路径支持，C→B 界 −1 由 bc 支持，B→A 界 −1 由 ab0 支持。逐项核对了原路径连续性、W/D 和端点，闭合界之和为 −1。目标 1.5 由节点 B 上的单约束给出矛盾。四次结果均已重新解析。当项目自带验证器换成独立种子 107，60 图、2087 种合法分配、271 个目标全部通过。

## 能力差距与复验条件

本次自构样例和额外随机样本中未发现裁决错误。输出提供了从原图重算见证所需的线 ID 和数值。独立复核当前需要手算或自行编程，verify.py 的公开 CLI 读取固定示例及随机生成图，不能接收用户导出的报告和原模型。普通使用者还须自行试探多个周期才能定位最优边界。两项都已发回负责人。

如深化为最小周期与证书接口，复验应包含本图 2.25 的可行解、2.249999 的负环、对平行边具体 ID 的核对，以及有意改动新线权或负环路径的副本是否被检查器拒绝。若交付仍限于给定目标，以上四个裁决和可独立读取的见证是保留条件。

## V3 独立复验

复验提交 `d96e8bef`，评审 ID 为 referee_f。再次执行本报告四个目标并重开证书，独立枚举六组势的最小周期仍为 9/4。两项旧能力差距均关闭：`python -B retimer.py parallel.json --optimal > optimal-local.json` 直接返回 2.25 的最优证书，`python -B check.py parallel.json optimal-local.json` 返回 verified/optimal、退出 0。新线权为 [1,2,1,0,1]，下界为 2.249999 的三约束闭环、界和 −1。

在评审生成的原件上逐一改动后另存，各次均用同一 check.py 命令重开。把 attainment 的 ab0 新权改成 3，返回 wrong retimed count on ab0；把 lower 所引 ab0 换成同端点的 ab1，返回 path does not support reported W/D；把 lower 的目标改为 2.249998，返回 target does not match requested period。三次退出码皆为 2。

`python -B verify.py --optimal --seed 115 --graphs 61 --raw /tmp/retimer-optimal-115.jsonl` 完成 61 个最优报告、2994 种合法分配、277 个目标（164 可行、113 不可行），无见证差异。最优性依赖输入延时为整数刻度的单时钟抽象；在该范围内，本轮审查没有保留问题。
