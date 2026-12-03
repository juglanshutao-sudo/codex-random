# 开发与验证记录

## V0 · 单环能否验证算法方向

使用者在课上会先标注每段运算延时，再决定移动哪一级流水寄存器。只报告通过或失败，无法说明哪条路径变短，也无法判断一个失败究竟来自电路本身还是求解方法。核心承诺是给这两种结果各附可复核的计算。实现困难在于端点延时的计数，以及平行边或同向多条约束的溯源。

预先指定四元环延时 [3,2,3,2]，反馈线上两个寄存器。若遍历守恒的全部十种分配得到的最小最大段长不是 5，或某个分配达到 4，则推翻示例预期。运行 `python3 v0/ring.py`，所有分配独立扫描每个起点直到遇到寄存器，原始结果见 evidence/v0.json。观察到最优 5、最差 10、目标 4 无解。V0 只覆盖单环，会遗漏支路之间同时移动边界的限制。

## V1 · 单目标闭环的验收口径

在正式实现前确定判据。固定随机种子，独立枚举强连通小图的合法整数势，下界取负的参考点到该点的路径寄存器和，上界取反向路径寄存器和；其他验证直接枚举零寄存器路径。任何一个可行性分歧、环上计数变化、见证不闭合、负和不成立或证据路径无法重算，都使此版验证失败。可行目标使用实际最长段而非势的唯一性作判定。扩展示例覆盖平行边、无连接点、零边环和小数临界值。

交付主入口 retimer.py 支持文件、stdin、目标覆盖、JSON 状态与错误码。构造 W/D 时剔除共同顶点的重复计时，BF 前驱保存约束身份，临界路径由独立 DAG 遍历重新测量。模型与参照阅读、产品边界见 README。交互均通过命令行，三个可编辑输入及其输出已存档。

运行 `python3 -B verify.py --raw /tmp/retiming-oracle.jsonl`，72 图、328 个目标、4124 个合法分配；可行 193、不可能 135，证据路径及退出码检查均通过。原始数据在 evidence/oracle.jsonl，摘要在 evidence/verify.json。运行三个示例分别返回 10→5、和为 −1 的三步负环、四条边的零寄存器环。V0 与 V1 入口可分别独立运行。

V1 等待独立评审。下一阶段优先修正评审能复现的问题；V3 候选是计算最小时钟周期并同时给出达到该值的分配和下一个更小候选为何失败的证明，减少用户反复调整目标的次数。

## V2 · 重开用户导出的报告

依据 referee_f 对 V1 dd296fae 的独立评审，复现 `python3 -B verify.py examples/parallel.json evidence/v2/feasible.json`，原命令报无法识别这两个位置参数，退出 2。评审给出的平行边电路已存为 examples/parallel.json。分别设置 2.250001、2.25、2.249999、1.5，得到可行、可行、三约束矛盾、单顶点 B 矛盾；按评审的种子 107 重跑 60 图、2087 个合法分配和 271 个目标，均通过。

新增 check.py，复用输入合法性约定，独立重算所有报告数字。检查器用按需 Dijkstra 加紧边 DAG 最长路复核 W/D，不调用求解器、Floyd 路径表或目标裁决。对正例逐边检查势差、再用递归依赖重算零寄存器关键路径；对反例校验线 ID、端点、原权重、最长延时、每个差分上界、闭合性与负总和。原电路目标和运行时覆盖值都可明确绑定。

```sh
python3 -B check.py examples/parallel.json evidence/v2/feasible.json
python3 -B check.py examples/parallel.json evidence/v2/infeasible.json --target 2.249999
python3 -B check.py examples/parallel.json evidence/v2/tampered-count.json
python3 -B check.py examples/parallel.json evidence/v2/tampered-path.json --target 2.249999
```

前两项 verified/0。第三项将 ab1 新计数从 2 减为 1，得到 wrong retimed count on ab1/2。第四项把来源 ab0 偷换成同端点的 ab1，得到 path does not support reported W/D/2。V2 接受的输入、篡改副本和源码摘要均在 evidence/v2。用户仍需手动搜索最佳目标。

## V3 · 带最优性证明的周期搜索

采用论文推论 6 中的候选集合，从最短寄存器路径的 D 值生成有序候选，在单调的可行性谓词上二分。复用 W/D 后，导出两份可单独阅读的子报告：最优周期的合法分配，以及低一个百万分之一单位时的矛盾。因每个路径延时之和必落在输入时间网格，两个相邻刻度足以证明全局最优。下界为零时仍可直接核验单节点超时。V3 检查器要求上下证据相邻、状态互补，且达到的周期等于所报最优值。

对同一个 referee_f 平行边图，V1/V2 要用多个目标夹逼，V3 单次运行得到 2.25 和 2.249999 两界，分别复现新线权 [1,2,1,0,1] 以及界和 −1。使用者可保存文件，在另一离线环境从原模型出发重验。命令与可比较的阶段产物如下。

```sh
python3 -B retimer.py examples/parallel.json --optimal > /tmp/retiming-optimum.json
python3 -B check.py examples/parallel.json /tmp/retiming-optimum.json
python3 -B check.py examples/parallel.json evidence/v3/tampered-gap.json
python3 -B verify.py --optimal --raw /tmp/retiming-optimal-oracle.jsonl
cmp /tmp/retiming-optimal-oracle.jsonl evidence/v3/oracle.jsonl
python3 -B verify.py --optimal --seed 107 --graphs 60
```

前两项生成并通过 V3 证书。第三项将下界改低两格，留下未证明区间，返回 rejected/2。种子 7321 的 72 个最优周期全部与 4124 个合法分配的穷举最优值一致，并逐条验算上界和负环；同一数据上 328 个目标判定保持通过。种子 107 的另 60 图，2087 个合法分配、271 个目标和 60 份最优报告均通过。真实文件往返还覆盖最小周期恰为一刻度以及路径总延时超过单元输入上限。逐图新旧数值见 evidence/v3/oracle.jsonl。全量 V1 的原始数据与保留的 evidence/oracle.jsonl 字节相同。

限制沿用闭合单时钟模型、六位十进制定点输入。优化目标仅为时钟周期，暂未考虑最少寄存器、固定端口延迟或复位初值。V2/V3 待独立复验。
