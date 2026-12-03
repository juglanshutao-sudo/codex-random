# 整簇换签 · 问题、文献与方法独立评审

评审者 `/root/review_math`，由 `/root` 派单，未参与该项目设计、实现或实验。批次 `20261202-e013739f2ac3`，P02，V1 提交 `a7f6d7e8dcfe246b8309702c3f9151ce2b42d8ca`。本次只读取冻结目录。

方案文件的 SHA-256 为 `41d877ce040ceb7070036274d6e5696282fd40c141faeb99ea4e5e942eca077e`，与所存校验文件一致。我查阅了 Git 父提交，该项目的方案、结果同时首次进入 V1 提交。哈希能证实内容对应，独立可查的 Git 历史尚不能证明落盘与运行的先后。上述先后由作者的阶段记录说明。

整簇完全随机决定了 70 种可能分派，尖锐零效应固定所有受试者的结局。Wang 与 De Gruttola 的研究还涉及配对、加权和阶梯楔形分派，Cochrane 的示例用设计效应近似修正分析。本项目的 8 个等大簇让每条真实分派都能枚举，并清楚区分 p 值粒度和簇内相关。[论文摘要与图 1](https://pubmed.ncbi.nlm.nih.gov/28464567/) · [Cochrane 23.1.4.1](https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-23)

**要求修改 M1。** 正文的独立层很容易被读成个体法在真实整簇试验也控制显著性。366/12870 需要同时对随机生成的 IID 结局求平均。给定实际观察到的一组结局，未来可重复的随机操作只有 70 种簇签。预案虽提到超总体，这条依赖尚无可以打开的条件反例。本人从冻结的 outcomes.npz 取 ρ=0 前 50 个数组，逐一固定 16 个结局。独立通过处理组求和产生 12870 个排序值和 70 个实际可观测值，以 2/70 阈值逐一判断全部实际分派。

| 每个固定结局数组中，被个体法拒绝的簇签数（总数 70） | 0 | 2 | 4 | 6 | 8 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 50 个数组中的出现数 | 24 | 13 | 5 | 6 | 2 |

整簇法在全部 50 个数组上均只拒绝 2/70。第 0、1 个数组的个体法分别拒 0/70、8/70。按数组和簇签平均，与将个体 p 值视为每一组固定结局都有效，具有不同含义；这个差异在 ρ=0 就能观察。所取前 50 组是评审设定的描述性切片，未用于原预案推断。

**验收。** 从既有原始文件提供给定层与重复编号的 70 签条件分派审计，报告两种方法各自可拒绝几签。能重建至少第 0、1 例和整簇 2/70 的对照。在结果附注写清楚条件与无条件分母及重抽内容，保留原 5000 次逐层区间。

## 复算命令

从上述冻结版本的项目根目录执行。以下为实际运行的评审探针，工作目录替代了临时脚本中的绝对冻结路径。

```bash
OPENBLAS_NUM_THREADS=1 python3 -B - <<'PY'
from pathlib import Path
from itertools import combinations
import numpy as np
p = Path.cwd()
with np.load(p/'evidence/v1/outcomes.npz') as z:
    ys=z['y'][0,:50].reshape(-1,16)
# Each row holds selected indices only. For balanced allocation the absolute difference
# is proportional to twice the treated sum minus the grand total.
cnt=[]
for y in ys:
    all_sums=np.sort(abs(2*y[np.array(list(combinations(range(16),8)))].sum(axis=1)-y.sum()))
    c_sums=abs(2*y.reshape(8,2).sum(axis=1)[np.array(list(combinations(range(8),4)))].sum(axis=1)-y.sum())
    tail=len(all_sums)-np.searchsorted(all_sums,c_sums-1e-12)
    cluster=[sum(c_sums >= x-1e-12) for x in c_sums]
    cnt.append(int(sum(tail*70<=2*12870)))
    assert sum(np.array(cluster)<=2)==2
from collections import Counter
print('rho0 fixed outcomes, count individual-reject assignments (out of 70):',sorted(Counter(cnt).items()))
print('first 12',cnt[:12], 'cluster 2/70 in all 50')
PY
```
