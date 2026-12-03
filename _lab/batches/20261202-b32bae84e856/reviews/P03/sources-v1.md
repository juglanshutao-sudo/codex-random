# P03 独立评审 A · 分组复测的板位成本

**判定：科学主张及其限定范围通过。** 在指定工业元件模型中，按测试数和按整板数选组确实可以得到不同最优方案。共同批次环境还可以使按独立模型设置的风险阈值失效。

审查版本为 V1，提交 `9cc3d20bbbdddd8d12af172b06e40a76eff75e56`。评审者为独立的文献与科学结论评审 A，未参加实现。初审时产品与任务书对该提交的只读差异为空，复验时逐一用 Git blob ID 核实临时副本的 20 个文件。以下命令从项目目录执行。

## 已有研究与假设

Dorfman 的 1943 年原文第 437–438 页以组阴性概率 (1−p)ᵏ 得到每人期望测试数；表 I 的 p=3% 与 2% 分别给出组长 6 与 8。2026 年 Scientific African 文章的定理 1 已经给出固定池长下总测试数超过容量的概率。因此，本项目可归属的贡献是把有限批次负载按两个有先后顺序的轮次分别整板向上取整，并给出余组、风险筛选和条件混合的可检查算例。Graff 与 Roeloffs 的原文给出了检测错误和错分成本会改变最优方案的依据。本文假定完美 OR 和单件检查、不同批次不共用板；这三项条件决定如何解释制造现场的效用。[Dorfman 原论文](https://webpages.tuni.fi/uta_statistics/liski-arkisto/mtt-perusteet10/mttp-kurssi10/Materiaalia/Dorfman-Ann1943.pdf) · [Scientific African 定理 1](https://www.sciencedirect.com/science/article/pii/S2468227626003145/pdf#page=5) · [Graff 与 Roeloffs](https://www.stat.cmu.edu/technometrics/70-79/VOL-14-01/v1401113.pdf)

## 独立的概率和逐批复验

核读 `plates.py`、`experiment.py`、`evidence/reversal.json`、`grid.csv`、`batch-mixture.csv`、`paired-batches.csv` 及验证脚本。主实现按各组的两个复测负载卷积，组长为一时已在首轮获得判定。独立复算把完整阳性组数直接看作二项随机变量，并为单个余数组另给一个随机变量，如下可不调用产品概率函数。

```sh
python -B verify.py
python -B plates.py examples/reversal.json
python -B - <<'PY'
from math import comb,ceil
from itertools import product
import csv
def oracle(n,p,C,k):
    g,r=divmod(n,k)
    z=1-(1-p)**k if k>1 else 0
    rem=[(0,1)] if r<=1 else [(0,(1-p)**r),(r,1-(1-p)**r)]
    G=g+(r>0)
    E=[0.,0.,0.]
    for j,(l,t) in product(range(g+1),rem):
        w=comb(g,j)*z**j*(1-z)**(g-j)*t
        load=k*j+l
        for i,v in enumerate((G+load,ceil(G/C)+ceil(load/C),load>C)):
            E[i]+=v*w
    return E
for n,p in [(48,.03),(96,.02)]:
    a={k:oracle(n,p,12,k) for k in range(1,25)}
    print(n,[min(a,key=lambda k:a[k][i]) for i in (0,1)])
for k in [4,6]:
    print(k,oracle(48,.03,12,k),.8*oracle(48,.01,12,k)[2]+.2*oracle(48,.11,12,k)[2])
rows=list(csv.DictReader(open('evidence/paired-batches.csv')))
errors=0
for r in rows:
    b=f"{int(r['defect_mask_hex'],16):048b}"
    for k in (4,6):
        v=sum(k for j in range(0,48,k) if '1' in b[j:j+k])
        errors+=v!=int(r[f'load_k{k}'])
print(len(rows),errors,[sum(int(r[f'load_k{k}'])>12 for r in rows) for k in (4,6)])
PY
```

现有 6 项测试通过。独立结果为 48 件选 [6,4]、96 件选 [8,8]（顺序均为最少测试、最少板）。主例 k=4 得 17.50594512 次测试、1.80853273 板、4.0173053% 超一复测板；k=6 得 16.01734376 次、1.90844164 板、13.5525273%。两种批次缺陷概率 1% 和 11% 的权重为 80% 和 20%，同一边际 3% 下，条件混合复算的超限概率分别变成 14.3081223% 和 17.9062613%。4096 组缺陷位串给出的两列复测量全部吻合，实际超限分别 165、547 批。相关性结论只指该混合反例；原文没有用 27/36 的网格反转比例去预测工厂发生率。

**修正及复验标准。** 本版未发现需要改动才能支持上述限定结论的科学错误。保留个位余组的首轮终判、严格大于 C 的超限定义、两轮分别取整及同一位串重放。此后若声称某实际产线可节省经费，需要按产线的分批方式、板位共用规则、检测错误与实际价格另取证，当前结论是每批期望开板数。
