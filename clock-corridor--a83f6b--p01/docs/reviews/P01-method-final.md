# P01 方法终审

**通过**。冻结提交 `e4c9ef5b554f68e864c5495c625881614935427b`，CPython 3.12.14，独立 git archive 目录。

重跑前次独立方法程序，3,072 行与 36 格汇总吻合。主结果 0.478428351，配对区间 [0.388734353, 0.590838509]。时间原点移动 10⁸⁰ 和增加处理时延的原探针仍通过。`python -B -m unittest -q` 通过 11 项。运行 `python -B benchmark.py evidence/trials.csv /tmp/result`，输出的两个 CSV 与提交文件逐字节一致。

V3 用独立尾概率求和复核 13 个单元的量化均值、偏差和标准差，最大数值差 2.84×10⁻⁹ µs。按每个种子独立重建前四组方向延迟，所有 256 行八次成块的交集中点及宽度一致。同样 32 次探测，四组单向队列分别重复八次，保持边际采样机制并改变独立样本数。该补充对照明确为探索性。此前通过的核心方法无待修项。

运行附录需在该项目目录使用 `python -B /tmp/finalmethod01.py`，使用 NumPy 仅用于审查参考程序。

<details>
<summary>独立参考程序</summary>

```python
from math import exp,sqrt,floor,log
from csv import DictReader
from statistics import mean
from random import Random
from pathlib import Path
import numpy as np
base=Path('evidence')
rows=list(DictReader((base/'theory.csv').open()))
reg={'S':(2000,2000,4000,4000),'Q':(2000,2000,8000,2000),'F':(8000,2000,4000,4000)}
def moment(scale):
    k=np.arange(1,round(50*scale)); survival=np.exp(-(k-.5)/scale)
    m1=sum(survival); return m1,sum((2*k-1)*survival)-m1*m1
worst=0
for row in rows:
    f,r,mf,mr=reg[row['regime']]
    n=int(row['independent_pairs']); af,vf=moment(mf/n); ar,vr=moment(mr/n)
    for k,want in [('rounded_bias_us',(f-r+af-ar)/2),('rounded_width_us',f+r+af+ar),('bias_sd_us',sqrt(vf+vr)/2),('width_sd_us',sqrt(vf+vr))]:
        err=abs(float(row[k])-want); worst=max(err,worst); assert err<1e-6,(k,row,want)
for row in DictReader((base/'clustered.csv').open()):
    rng=Random(int(row['seed'])); truth=rng.randrange(-50000,50001)
    pairs=[(2000+round(-log(1-rng.random())*8000),2000+round(-log(1-rng.random())*2000)) for _ in range(4)]
    f=min(p[0] for p in pairs);r=min(p[1] for p in pairs)
    assert (float(row['intersection']),int(row['width']))==(truth+(f-r)/2,f+r)
print('13 independent tail-moment checks, maximum discrepancy',worst,'us; all 256 clustered outcomes validated')
```

</details>
