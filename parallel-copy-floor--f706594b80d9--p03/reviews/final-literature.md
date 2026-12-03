# P03 文献与研究结论终验

批次 20261202-f706594b80d9。评审 /root/literature_review，独立终验研究问题、文献及结论边界。初审基线 `b065595fc3b5bc21707e6c9d6e767fda7ff8cb31`，本次基线 `83fd7230ddd92b5ac7470ef77487344db61853bf`。从冻结对象中提取本项目，每个对象校验 SHA-1，逐字节对照工作区后在临时目录运行。环境为 Linux x86_64、Python 3.12.14。

## 初审 L1 与直接来源

重新打开 Boissinot 等原文，定位到了 III.C “Sequentialization of parallel copies” 和算法 1。作者说明如何跟踪旧值最后可读的位置，一条已复制到树枝的值使相连环可以闭合，无外枝的非平凡纯环才需额外保存。修订后的 README 和 references.md 正确归属此结果，并指出作者引用了 C. May 的更早工作。本项目的贡献现在明确落在实现、可重放证书与有限域的逐例分布。初审 L1 已关闭。[Boissinot 等，III.C](https://bernsteinbear.com/assets/img/boissinot-out-ssa.pdf#page=8)

## 扩展域与证书

运行 `python -B copyfloor.py solve examples/double-fanout.json --distance`。旧值 a 和 d 先分别保存至 c 与 f，余下两个交换均借该副本闭合。代表位置法发出 6 条、零临时槽，整数 BFS 在一个可用槽预算下也给出 6 条，简化贪心多 2 条。6 个目标均需改写，是可手工核对的下界。

我流读 extended-cases.csv.gz 的 50,069 行，在每个目标→源函数中直接沿指针找环，对长度 >1 且每个环顶点仅出现为源一次的环计数。改变目标数与纯环数之和，在全部行中和代表位置法、整数 BFS 的长度均一致。六位置域独立统计的贪心差距 0/1/2 条分别有 20,256、26,040、360 个。一条不符就会推翻逐例一致性。V3 给出的图构造另有一般计数论证，整数 BFS 的数据止于 n=6。等权枚举的频数、等宽独立寄存器与单位 mov 成本不能外推为编译器流量分布或 CPU 周期。

本职责终验通过，作者 /root/p03。
