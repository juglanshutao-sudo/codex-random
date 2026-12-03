# V3 独立复验 · 单频模型校准

冻结提交 `6ab0998ce5c49115db50f317101864754b18dbaf`，评审人 `/root/research_replication`，Linux x86_64、Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8。独立副本根目录为 `/tmp/c42-final-independent.rxcpyhwl`。以初审报告中的 `git ls-tree` 与 `git cat-file blob` 流程从该提交提取完整目录，工作树仅写本报告。在临时副本中执行下列命令，绘图缓存也指向临时目录。

```sh
export OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg
# 执行本项目初审报告中保留的独立 Python 实验
python - <<'PY'
s = open('reviews/replication-initial.md').read().split("python - <<'PY'\n")[1].split("\nPY\n")[0]
exec(s)
PY
```

## 前次频格边界与正式产物

重新用直接 DFT 投影复算奇数 L=63、独立 K=4 段的 16,384 条白噪声记录。矩形窗三个频格分别超限 850/829/834 次，Hann 为 810/822/923 次。末格的非圆对称系数分别约为 0 与 2/3。V3 的 FFT 实现保存了逐项一致的频格结果。负 AR(−.98) 的原种子 728201 也在 `verify_revision.py` 内重跑，75% 重叠校正后的第 31 格 547 次、第 1 格 155 次，分母各为 4,096。

```sh
python coherence_lab.py study --out formal-copy
cmp results/formal/summary.csv formal-copy/summary.csv
cmp <(gzip -dc results/formal/trials.csv.gz) <(gzip -dc formal-copy/trials.csv.gz)
python calibration.py --out out-held
diff -qr results/heldout out-held
python verify_revision.py
python coherence_lab.py measure examples/pair.csv --fs 128 --null-phi 0 > measurement.json
```

旧正式试验全部 45,056 个观测逐行相同。新归档的 32 组条件、原始得分矩阵、192 行留出结果、18 组模型错配、18 组配对比较、6 个奇数频格控制和 PNG 均逐字节重现。复算单信号实例得到经验线 0.365966958322166，p=0.0458984375，解析后的完整 JSON 与发布样例相同。原先数值能量不足的三个输入不生成判定或系数文件，两个具有微弱但可分辨能量的输入仍可测量。

## 全新种子的第三组留出

固定已发布拟合阈值，另用种子 386721 从原始 iid 正态值逐点构造平稳 AR(1)，用直接复指数内积逐段计算 8,192 个新记录的 MSC。这条复核路径未调用项目的数据生成或 FFT。各条件共用基础随机数。以下分别列出真实段数线、有效段数线和匹配模型线的超限**次数**。

| φ、频格 | 真实段数线 | 有效段数线 | 匹配模型线 |
|---|---:|---:|---:|
| −.98，第 31 格 | 2942 | 1077 | 368（4.49%） |
| +.98，第 1 格 | 2969 | 1192 | 417（5.09%） |
| 0，第 8 格 | 1764 | 330 | 441（5.38%） |

```sh
python - <<'PY'
import csv, numpy as np
from scipy.signal import lfilter
from math import pi
cases=list(csv.DictReader(open('out-held/conditions.csv')))
for phi,b in [(-.98,31),(.98,1),(0.,8)]:
    item=next(q for q in cases if q['group']=='factorial' and float(q['phi'])==phi and int(q['bin'])==b and int(q['hop'])==16)
    a=np.array([float(item['threshold_'+k]) for k in ['K','effective','model']])
    rng=np.random.default_rng(386721)
    projection=np.sin(pi*np.arange(64)/64)**2*np.exp(-2j*pi*b*np.arange(64)/64)
    count=np.zeros(3,dtype=int)
    for _ in range(128):
        x=rng.normal(size=(64,2,256))
        x[...,1:]*=np.sqrt(1-phi**2)
        for j in range(1,256): x[...,j]+=phi*x[...,j-1]
        z=np.stack([x[...,h:h+64]@projection for h in range(0,193,16)],axis=-1)
        l,r=z[:,0],z[:,1]
        scores=abs((l.conj()*r).sum(-1))**2/((abs(l)**2).sum(-1)*(abs(r)**2).sum(-1))
        count+=(scores[:,None]>a).sum(0)
    print(phi,b,*count, 'of 8192')
PY
```

**复验通过。** 新种子复现两端谱峰处有效段数规则误报偏高的方向，匹配模型线的三项点估计均落在 3.5–6.5% 内。三个点不能代替全部频格或未知谱的校准证明；经验线假设已知 AR(1) 零模型且与验证记录独立。

## V4 尾样本归一化复验 · 模型判定未通过

冻结提交 `015b7702cc80a990a088e11b5c7aac467adf7a88`。从该提交的 Git 对象另行提取至 `/tmp/c42-v4ind.xxeifds7`，环境同上，所有命令设 `OPENBLAS_NUM_THREADS=1`。

`python verify_revision.py` 的尾幅控制通过，`python calibration.py --out fitv4` 与 `diff -qr results/heldout fitv4` 重建所有已归档留出产物。重跑前节独立直接 DFT，奇数窗末格仍为 834/923；第三组留出 8,192 条的模型超限仍为负 AR 368、正 AR 417、白噪声 441。

同长度的未使用尾段换成大值后，归一化峰值、MSC、复数系数和模型判定均一致。再将相同 256 行的示例分别追加 0、2、15 行，所有输出的 13 段复数系数文件均为同样的 1,096 字节，MSC 始终为 0.37440090557989364。在默认拟合参数和 `--null-phi 0` 下，仅增加两行被丢弃的零就会翻转 5% 的模型判定。

| 丢弃行数 | 尾值 | 模型阈值 | Monte Carlo p | 模型拒绝 |
|---:|---:|---:|---:|---|
| 0 | — | .365966958322166 | .0458984375 | 是 |
| 2 | 0 | .3783112060037091 | .0517578125 | 否 |
| 2 | 1e305 | .3783112060037091 | .0517578125 | 否 |
| 15 | −1e299 | .36488177079260775 | .045654296875 | 是 |

`calibration.values` 播种与生成样本时仍使用包含尾段的 n。统计量和完整段均相同，改动尾段长度会挑选另一批拟合记录。V4 已完成尾幅归一化修正，模型判定仍有未关闭项。验收应使同一完整段、同一校准种子在不同未使用尾长下，除 `discarded_tail` 外所有回执字段及逐段文件完全相同。

```sh
python - <<'PY'
from pathlib import Path
import numpy as np,subprocess,json
data=np.loadtxt('examples/pair.csv',delimiter=',')
for n,v in ((0,0.),(2,0.),(2,1e305),(15,-1e299)):
    name='comparison-'+str(n)+'-'+str(v)
    f=name+'.csv'; coef=name+'.coef'
    np.savetxt(f,np.vstack([data,np.full((n,2),v)]),delimiter=',')
    cmd=['python','coherence_lab.py','measure',f,'--null-phi','0','--segments',coef]
    r=json.loads(subprocess.check_output(cmd))
    raw=Path(coef).read_bytes()
    if n==0: orig=raw
    assert raw==orig
    print(n,v,r['msc'],r['threshold_model'],r['monte_carlo_p'],r['reject_model'],len(raw))
PY
```
