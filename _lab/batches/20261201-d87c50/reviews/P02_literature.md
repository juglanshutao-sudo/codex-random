# P02 Forward Ledger · 文献与判据独立复核

审查者 `/root/sources`。复核 2026-12-01 冻结提交 `a41e7f3f312614de594fba005d7d682b4056be97` 的独立 git archive 副本。CPython 3.12.14 标准库。已读模型定义、研究方案、CLI、归一化与递推源码、数值结论及阶段记录。

每步缩放系数是条件观测概率，乘积给出序列证据。对数域的最大值平移解决归约的动态范围问题，舍入误差分析针对已给定的输入值。两项资料均不能保证从有理输入至最终 HMM 似然的总误差。项目对四状态模型、确定性符号流、长度、容许误差与提前终止都作了限定。非零布局的 2 倍差异是访问计数，成果没有把它当作基准计时。[Gundersen，缩放推导](https://gregorygundersen.com/blog/2022/08/13/hmm-scaling-factors/) · [Blanchard、Higham 与 Higham，§4](https://www.pure.ed.ac.uk/ws/portalfiles/portal/150063512/paper.pdf)

**独立反例。** 在单状态模型上观测一次符号 0。初始权重及转移权重均为 1，发射权重为 [1,10³²³]。模型可接受这个仍为非零的二进制 64 位次正规概率。解析对数等于 −ln(1+10³²³)。CLI 的 80 位参考值为 −743.7349850370767，三个方法均为 −743.7469247408213。绝对误差约 0.0119397，所有方法均正确判为正概率。此例没有递推累积，也没有任何转移访问。

```python
import json, subprocess, sys, tempfile
from decimal import Decimal, localcontext
with tempfile.NamedTemporaryFile("w") as f:
    json.dump(dict(initial=[1],transition=[[1]],emission=[[1,10**323]]), f)
    f.flush()
    subprocess.run([sys.executable,"-B","ledger.py","evaluate",f.name,"--symbols","0"],check=True)
with localcontext(prec=100):
    print(-(Decimal(10)**323+1).ln())
```

**修订建议。** 补充从输入有理概率舍入为次正规 binary64 的有限误差例，说明 C1 与此例的误差来源不同。即使在对数域中，先取 float 再取 log 仍会继承原始概率的相对舍入误差。如果保留现行算法，在文档中给出该边界及复现输入即可。也可从有理数稳定地初始化对数并保留现有普通数值及准确性回归。H1/H2/H3 与 C1 都针对已登记的输入，据此例不能否定其结果；长度 512/2048 也是首次失效的已采样长度。
