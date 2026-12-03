# 双探针盲频 · V1 独立复现

独立评审任务为复现与反例，评审人 `/root/repro_review`。批次 `20261202-f706594b80d9`，V1 冻结提交 `b065595fc3b5bc21707e6c9d6e767fda7ff8cb31`。在运行前将四个课题的 84 个受版本控制文件逐一按 Git blob 算法计算 SHA-1，与 `git ls-tree -r` 的记录核对，并在 `/tmp` 中运行核对过的副本。以下命令均在本课题的独立副本目录执行。Linux，CPython 3.12.14。 NumPy 2.3.5。

## 发布数据回放

```sh
python study.py invert examples/pressures.csv --output replay/inverted.csv
python study.py sweep --config examples/study.json --output replay
python audit.py replay
cmp replay/inverted.csv examples/inverted.csv
cmp replay/frequencies.csv results/frequencies.csv
cmp replay/coverage.csv results/coverage.csv
python -c 'import gzip; print(gzip.open("replay/replicates.csv.gz").read() == gzip.open("results/replicates.csv.gz").read())'
```
9 行样例反演、5400 行逐频表及 54 行覆盖表逐字节相同。194400 行逐种子反演的解压数据逐字节相同。独立从复数估计重算误差，每频排序取第 35 项，不等距吸声端合并误差条件得到下表。

| 方法 | 通过/频点 | 10 个近盲频 p95 中位数 | 70 Hz 的 p95 | 3430 Hz 的 p95 |
|---|---:|---:|---:|---:|
| 固定 | 71/100 | 0.18535132 | 0.32547311 | ∞ |
| 择优 | 90/100 | 0.03160385 | 0.29965448 | 0.02368828 |
| 三点 | 90/100 | 0.02409049 | 0.28453675 | 0.02729675 |

## 近盲频的纯反射波

记录中仅有 B=1 的反向行波，入射系数 A 精确为零。3430.01 Hz 的固定对给出 κ=218360.5819、状态 `ill`、R=−6.871947674×10¹⁰+i、α=−4.722366483×10²¹。3430.000001 Hz 给出 R=1806777.747+1032444.713i。两个三通道方法在两频点都返回 `no_incident_wave`。模拟主结论复现，但固定对在舍入误差主导分母时向使用者输出了一个无定义比值。建议 P01 实现作者按条件数和数据精度估计分母的不确定度，增加同一 CSV 反例与可分辨小入射波的对照测试。状态为 V1 待修复及复验。

下列命令含原始对照的抽取方式。

```sh
python - <<'PY'
import csv, numpy as np
with open('outgoing.csv','w',newline='') as out:
    w=csv.writer(out)
    w.writerow(['layout','frequency_hz','p1_real','p1_imag','p2_real','p2_imag','p3_real','p3_imag'])
    for f in (3430.01,3430.000001):
        x=np.array([.032,.082,.119])
        p=np.exp(-2j*np.pi*f*x/343)
        w.writerow(['staggered',f,*[n for z in p for n in (z.real,z.imag)]])
PY
python study.py invert outgoing.csv --output outgoing-result.csv
cat outgoing-result.csv
python - <<'PY'
import csv,gzip,collections,math,statistics
from math import sin,pi
g=collections.defaultdict(list)
with gzip.open('replay/replicates.csv.gz','rt') as f:
    for r in csv.DictReader(f):
        if (r['layout'],r['termination'],r['errors'])==('staggered','absorber','combined'):
            v=complex(float(r['R_real']),float(r['R_imag'])) if r['R_real'] else complex(float('inf'))
            g[r['method'],int(r['frequency_hz'])].append(abs(v-(.25-.30j)))
for m in ('fixed','best_pair','least_squares'):
    q={f:sorted(e)[34] for (k,f),e in g.items() if k==m}
    near=[e for f,e in q.items() if 1e-10<abs(sin(2*pi*f*.05/343))<.15]
    print(m,len(q),sum(v<.05 for v in q.values()),len(near),statistics.median(near),q[70],q[3430])
PY
```
