# 岔口长链 · 问题、文献与方法独立评审

评审者 `/root/review_math`，由 `/root` 派单，未参与该项目设计、实现或实验。批次 `20261202-e013739f2ac3`，P04，V1 提交 `cdf60ed5a4d5afbdca36f5ae225dd2976c6692c1`。本次只读取冻结目录。

方案文件的 SHA-256 为 `20467d8ad8ac8389d342a0144b7802973e2692cc36f75b8bee9ec028d8478e98`，与所存校验文件一致。我查阅了 Git 父提交，该项目的方案、结果同时首次进入 V1 提交。哈希能证实内容对应，独立可查的 Git 历史尚不能证明落盘与运行的先后。上述先后由作者的阶段记录说明。

原文第 II 节和图 2、4 给出路径加权、终点无路时的处理，以及固定首步的约定。我独立读取 OEIS 官方文本的 %S、%T、%U 行，得到 c₁₄=2,374,444、c₂₄=46,146,397,316。Jensen 论文摘要确实报告到 71 步，又被 OEIS 列为计数来源。这些来源共同确定这里的计数约定。[Rosenbluth 原文](https://www.peterbeerli.com/classes/images/archive/1/1e/20140128134414%21Rosenbluth_1955.pdf#page=3) · [OEIS A001411](https://raw.githubusercontent.com/oeis/oeisdata/main/seq/A001/A001411.seq) · [Jensen 2004](https://arxiv.org/abs/cond-mat/0404728)

**要求修改 M1。** 生长法的等尝试方差方向在本模型可证明。对 n≥1 的每条合法路径 ω，W(ω)=∏aᵢ≤4·3ⁿ⁻¹=M，首步四选一，以后至少排除了来路。按生长提议概率 1/W(ω) 加总，E生长[W²]=Σ合法路 W(ω)≤cₙM。盲采对各合法路的提议概率是 1/M，因此 E盲采[W²]=cₙM。两法平均均为 cₙ，同减 cₙ² 得生长方差至多等于盲采。n≤3 时相等；n≥4 时存在绕半个方块再向外延长、经历少于三岔的合法路径，不等号严格。具体降幅和 50% 门槛仍值得实验。

**要求修改 M2。** 工作量会改变“何时值得使用”的答案。按生产实现的 visited 集合成员测试计数，盲采每个提议查一次，生长每个提议查四次，陷死发现仍须查四次。读取全部 294,912 行，从 accepted_steps 与停止原因重建查询次数。一个适合预算比较的描述量为单次权重样本方差乘以该法平均查询数，它估计同一足够大的预期查询预算下、独立试次均值的方差系数。原数据形成的两个确认长度如下。

| n | 平均查询数，盲采 / 生长 | 等尝试方差降幅 | 按查询系数的生长相对变化 |
| --- | ---: | ---: | ---: |
| 14 | 10.5862 / 55.6870 | 68.629% | 增加 65.020% |
| 24 | 13.0207 / 92.7472 | 75.395% | 增加 75.262% |

这忽略构造候选列表、随机数、Python 容器的墙钟开销。一个可优化的实现可以跳过直接回退邻居，两种实现应依各自实际开销重新测量。这个事后代理不改变 5000 次区组 bootstrap 的原判定。

**验收。** 在模型定义下给出二阶矩比较的推导与 3 步反例；说明 50% 门槛属于实验结论。把成本指标的公式、每次失败所耗查询数、分母、可执行复算和代表样本加入说明。如改用墙钟，固定独立预算、给出重复和环境，并维持原等尝试表。

## 复算命令

从上述冻结版本的项目根目录执行。以下为实际运行的评审探针，工作目录替代了临时脚本中的绝对冻结路径。

```bash
OPENBLAS_NUM_THREADS=1 python3 -B - <<'PY'
from pathlib import Path
from collections import defaultdict
from fractions import Fraction
import gzip,csv,statistics
p = Path.cwd()
d=defaultdict(lambda:[[],[]])
with gzip.open(p/'evidence/attempts.csv.gz','rt') as inp:
    for r in csv.DictReader(inp):
        n=int(r['n']); a=int(r['accepted_steps']); method=r['method']
        checks=(a+(r['outcome']!='success'))*(4 if method=='growth' else 1)
        ws,cs=d[n,method]; ws.append(int(r['weight'])); cs.append(checks)
for n in (4,8,14,24):
    v={}; c={}
    for m in ('blind','growth'):
        ws,cs=d[n,m]
        c[m]=statistics.mean(cs)
        v[m]=float(statistics.variance(ws))
    print(n,'mean lookups blind/growth',round(c['blind'],4),round(c['growth'],4),'var reduction',round(1-v['growth']/v['blind'],5),'var x lookup reduction',round(1-v['growth']*c['growth']/(v['blind']*c['blind']),5),'cost break even',round(v['blind']/v['growth'],4),'observed cost ratio',round(c['growth']/c['blind'],4))
PY
```
