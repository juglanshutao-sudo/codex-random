# 独立复现与反例评审

审查对象为 P02 的 `864d26c6623eff7aba84551ccb30f66187b8d600`，日期为 2026-12-01，评审任务 ID 为 `/root/research_reproduce`。按该提交中 14 个文件的 Git blob ID 校验内容后，在新建临时目录运行。解释器为 CPython 3.12.14。以下命令从快照项目根目录执行。

## 原始数据复现

```sh
mkdir output
python evidence/v0_probe.py > output/v0.txt
python -m unittest discover -s tests -v
python experiment.py --config configs/smoke.json --out output/smoke
python experiment.py --config configs/study.json --out output/study
diff -r evidence/study output/study
cmp evidence/v0.txt output/v0.txt
wc -l output/study/*.csv
sha256sum output/study/*
```

6 项测试全部通过。V0 文本和完整结果目录逐字一致，包含 240 条观察和 3,840 条逐节点记录。观测表 SHA-256 为 `f6e9b76ce2c1a9ab5216becf376130db356f81d6f78748a8beb55e5b6a8bc653`，节点表为 `7025448d55e163c90c04d41c71d6c4454b729b39e33929e1d6ec17a597224e21`。独立按节点重算后，240 个条件中两个峰值与观察表全部相等。标准组均匀峰值的 8/8 次胜出、4/8 次请求加权反转和一次持平均可复现。

## 中等 · 极端合法热点份额丢失严格排序

按下方代码生成可重放的配置。权重以整数存储，观察表与报告比较的峰值使用二进制浮点。种子 11 的均匀峰值差为负，精确请求峰值差却为正，所以应计一次严格反转。报告给出请求峰值差为零、两种子中零次反转。种子 14 的精确请求峰值差亦被舍入为零。这个问题不会改变默认半数热点的归档结论。

| 种子 | HRW 减 ring128 精确请求峰值 | 独立浮点峰值之差 |
| ---: | ---: | ---: |
| 11 | 19/295075847585314897920 | 0.0 |
| 14 | −5/59015169517062979584 | 0.0 |

**关闭条件**：在同一条件内直接比较最忙节点的整数请求单位，或用有理数求差和判断符号，再格式化显示。为严格差非零但格式化为零的情况标注方向，测试种子 11 的反转计数。

```sh
python - <<'PY'
import csv, json
from fractions import Fraction
from pathlib import Path
from collections import defaultdict
from statistics import median
cases=defaultdict(list)
for r in csv.DictReader(open('output/study/nodes.csv')):
    key=tuple(r[k] for k in ['case','seed','method','vnodes','event'])
    cases[key].append([int(r['keys']),int(r['units'])])
obs=list(csv.DictReader(open('output/study/observations.csv')))
for r in obs:
    key=tuple(r[k] for k in ['case','seed','method','vnodes','event']); v=cases[key]; n=len(v)
    for i,field in enumerate(['key_peak','demand_peak']):
        assert float(r[field])== n*max(z[i] for z in v)/sum(z[i] for z in v)
print('reconstructed all',len(obs),'key and demand peaks')
cfg={'seeds':[11,14], 'virtual_nodes':[128], 'cases':[{'name':'concentrated','nodes':16,'keys':4096,'hot_share':str(Fraction(2**60-1,2**60))}]}
Path('output/concentrated.json').write_text(json.dumps(cfg))
PY
python experiment.py --config output/concentrated.json --out output/concentrated
python - <<'PY'
from fractions import Fraction
import csv
r=list(csv.DictReader(open('output/concentrated/nodes.csv')))
for seed in ('11','14'):
    peaks={}
    for m in ['hrw','ring']:
        v=[int(t['units']) for t in r if t['seed']==seed and t['method']==m and t['event']=='base']
        peaks[m]=Fraction(len(v)*max(v),sum(v))
    diff=peaks['hrw']-peaks['ring']
    print(seed, 'exact request-peak diff',diff,float(diff),'float differences',float(peaks['hrw'])-float(peaks['ring']))
PY
```

## 新种子检验外推边界

保持 16 节点、4,096 键和 128 令牌不变，对原方案外的种子搜索。种子 33 的 HRW 最忙节点有 295 个键，ring128 有 290 个，峰值分别为 1.15234375 和 1.1328125。新样本反转了原八个种子一致的方向。它构成普遍胜出的反例，原报告已把 8/8 限定在预设样本。

```sh
python - <<'PY'
from collections import Counter
from experiment import Placement
for seed in range(20,151):
    peaks=[]
    for method,v in [('hrw',0),('ring',128)]:
        place=Placement(method,range(16),v,seed)
        peaks.append(max(Counter(place.owner(k) for k in range(4096)).values()))
    if peaks[0]>peaks[1]:
        print('first contrary seed from 20',seed,*peaks)
        break
PY
```

## V3 独立复验

任务 `/root/research_reproduce` 于 2026-12-01 从提交 `da9b2bf9ba58c5511c855b5f01e40237f9d892c0` 的 24 个已核对 Git blob 的文件建立独立临时目录，用 CPython 3.12.14、Matplotlib 3.10.8 执行以下命令。

```sh
python -m unittest discover -s tests -v
python experiment.py --config configs/study.json --out output/study
diff -r evidence/study output/study
python experiment.py --config configs/interior.json --out output/interior
cp evidence/capacity.png output/capacity-saved.png
python evidence/plot_capacity.py
cmp output/capacity-saved.png evidence/capacity.png
sha256sum output/study/*
```

11 项测试通过。完整研究的四个文件、容量图均逐字重现。新版 240 行观测表的 SHA-256 为 `42a3fb819a826a88c8c9b7d941ee10936b8f10ea49838795bed7cb21ac7b2487`。从逐节点键数和热点所在节点重新计算各节点实际需求，遍历 1/64 间隔的合法份额并加入可行区间端点。共 13,163 项直接负载核对均与区间判定一致。四键反例返回闭区间 [5/12, 7/12]。

```sh
python - <<'PY'
import json
from fractions import Fraction
from pathlib import Path
cfg={'seeds':[11,14],'virtual_nodes':[128],'cases':[{'name':'concentrated','nodes':16,'keys':4096,'hot_share':str(Fraction(2**60-1,2**60))}]}
Path('output/concentrated.json').write_text(json.dumps(cfg))
PY
python experiment.py --config output/concentrated.json --out output/concentrated
rg 'reversed the ranking|\| 11 \||\| 14 \|' output/concentrated/report.md
```

**结论**。容量区间与原始负载相符。上文 V1 发现的严格反转误判已关闭。对原检查的分母 2⁶⁰ 与种子 11、14，新报告保留两个带符号的精确差值，分别为 +304/4721213561365038366720、−400/4721213561365038366720，正确报告两种子中一次严格反转。
