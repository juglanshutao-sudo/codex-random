# P01 · 研究问题、文献定位与反例复核

**结论：通过本评审项。** 在登记的光量校准基线上，匹配核和 ±20% 错配核的三个判定可复现。核宽高估时的优势方向会随固定策略的校准方式改变。

独立任务 `/root/review_literature/P01`，冻结提交 `9580ca95ecbbea14958a8a00cf356567782d260e`，在 `/tmp/preflight-lit-9580/photon-stop--7f42--p01` 的副本复核。Linux x86_64，Python 3.12.14，NumPy 2.3.5，SciPy 1.17.0。未修改被评版本。

## 文献与估计目标

Coakley 将观测对半拆分，用另一半的条件似然确定 EM 停点，交换角色并平均两次估计。项目使用 80/20、候选步上的全局最小验证损失、全量重拟合及对象域误差。这个差异支持一个可检验的实验问题；原作者对留出停止的优先权得到承认。IAEA 页面直连在本次网络工具中受限，核对了其索引及 NIST 1991 年出版物目录条目。Neufeld 等说明对固定强度的 Poisson 观测进行二项拆分得到独立成分。已知一幅实现的总计数时两部分相关，五拆分仍须按图像聚类。Liu 与 Stallinga 分别研究了局部梯度共识与传递函数误设，其测量不能替代本实验。scikit-image 的例子采用预定迭代数，未给出本项目的错配比较。[Coakley/NIST](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication305supp23.pdf#page=202) · [数据拆分](https://www.jmlr.org/papers/v25/23-0446.html) · [梯度共识 RL](https://pmc.ncbi.nlm.nih.gov/articles/PMC13271214/) · [scikit-image](https://scikit-image.org/docs/stable/auto_examples/filters/plot_deconvolution)

## 原始读数与反例

独立命令 `OPENBLAS_NUM_THREADS=1 python3 /tmp/preflight-lit-9580/research_controls.py photon`。从 `evidence/main/curves.csv.gz` 按图取 sensor_nll 最小的步，再查该步全计数 NMSE，以对象均方误差的组均值之比作比较。三组各 288 张、每张 13 个候选，按原开发规则复得 +3.1761%、+0.6296%、−3.8990%。正文中选定的个图失败同样可复核。在 `evidence/failure/images.npz` 中对真图计算 `sum((image-truth)**2)/sum(truth**2)`，选中图为 2.18085982，oracle 为 0.17819115。逐像素 train 加 validation 与 counts 完全相等，计数 947 + 229 = 1176。

探索性对手额外知道被模拟的核错配级别，在开发集内按「光量 × 核系数」独立选固定步数，仍不接触留出真值。三个核的步数组（按光量从低至高）为 (1,2,6)、(1,4,10)、(2,6,12)，对应自选相对变化 +3.8176%、+1.5677%、+4.3657%。第三个比较方向翻转。真实部署时真核一般未知，因此这项对照用于隔离共享固定策略的影响，不能替换登记终点。

**范围。** 对当前均衡、仿真、已知真值的积分指标，核宽匹配时 5% 降幅遭到反驳，两个边界组符合预设增损容许线。开发校准条件、对象族权重及候选范围必须随结论保留。置信声明为按核分别作出；未验证真实显微镜或其他 PSF 家族。

## 可移植复算脚本

把以下代码另存为 review.py，执行 `python3 review.py /path/to/project-copy`。

```python
import csv, gzip, json, math, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
from scipy.optimize import brentq, minimize_scalar

def p(_):
    return Path(sys.argv[1])

def load(path):
    with (gzip.open(path,'rt') if path.name.endswith('gz') else path.open()) as f: return list(csv.DictReader(f))

def photon():
    curves=load(p(1)/'evidence/main/curves.csv.gz')
    dev=defaultdict(lambda:defaultdict(list)); cases=defaultdict(list)
    for row in curves:
        part,fam,exp,k,idx,step,nll,mse=[row[i] for i in ['partition','family','exposure','kernel_factor','sample','iteration','sensor_nll','object_nmse']]
        if part=='development':dev[(exp,k)][int(step)].append(float(mse));continue
        cases[(fam,exp,k,idx)].append((int(step),float(nll),float(mse)))
    tuned={key:min(values,key=lambda s:np.mean(values[s])) for key,values in dev.items()}
    book={};sums=defaultdict(list)
    for key,arr in cases.items():
        f,e,k,i=key; scores={s:v for s,_,v in arr}; sel=min(arr,key=lambda x:x[1]);oracle=min(arr,key=lambda x:x[2]); tuned0={'0.5':1,'2.0':3,'8.0':8}[e]; book[key]=(sel[2],scores[tuned0]);sums[k].append([sel[2],scores[tuned0],scores[tuned[(e,k)]]])
    for k,ar in sorted(sums.items()):
        mean=np.mean(ar,0);print(k,'n',len(ar),'steps',[tuned[(i,k)] for i in ['0.5','2.0','8.0']], 'vs pooled/per-kernel %',100*(mean[0]/mean[1:]-1))
    f=p(1)/'evidence/failure/images.npz'; data=np.load(f);print('failure arrays', list(data),[(x,data[x].shape) for x in data])
    corr=[]
    for key,arr in cases.items():
        f,e,k,i=key
        if k=='1.0':corr.append((book[key][0]-book[key][1],f,e))
    print('matched frac worse',np.mean([v>0 for v,_,_ in corr]),'by family', {f:np.mean([v for v,ff,_ in corr if ff==f]) for f in ['line','points','steps']})

photon()
```
