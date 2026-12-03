# 声管第三探头 · V3 独立终验

独立复现评审人 `/root/repro_review`，批次 `20261202-f706594b80d9`。以下命令在冻结 V3 的临时副本中执行。环境为 Linux x86_64，CPython 3.12.14，数值与绘图工具分别为 NumPy 2.3.5、SciPy 1.17.0 和 Matplotlib 3.10.8。

```sh
dir=duct-blind-bands--f706594b80d9--p01
mkdir -p "/tmp/f706-repro-final/$dir"
git archive "83fd7230ddd92b5ac7470ef77487344db61853bf:$dir" | tar -xf - -C "/tmp/f706-repro-final/$dir"
cd "/tmp/f706-repro-final/$dir"
export OPENBLAS_NUM_THREADS=1 MPLCONFIGDIR=/tmp/f706-review-mpl XDG_CACHE_HOME=/tmp/f706-review-cache
```

## 初审反例复验

重新输入初审使用的纯反向行波，3430.01 和 3430.000001 Hz 的固定对均返回 `no_incident_wave` 和空比值，V1 曾分别错误返回量级 10¹⁰ 和 10⁶ 的有限反射系数。新样例同时保留真实的可辨分母，在同两频率的固定对估得 R 实部 1000028.766 与 99.99537402，对应真实值 1000000 与 100。无解和大幅值两种情形已经区分。

## 重跑与独立计算

```sh
python study.py invert examples/near-null.csv --output mine-near.csv
cmp mine-near.csv examples/near-null-inverted.csv
python study.py sweep --config examples/study.json --output replay
python audit.py replay
python placement.py --output replay/placement
python placement_figure.py replay/placement
diff -qr results/placement replay/placement
python -B -m unittest -q
```

原扫频通过 194400 行逐种子审计。选位输出目录含 81 个位置、162 个工况、41472 个逐频尾部误差和 29160 个复数样本，表格、压缩文件与图像完全匹配。14 项单测通过。用直接复矩阵 SVD 重算 81 个训练候选，100 mm 处最差 κ=3.08725211，第二名 99 mm 为 3.12488651。训练与测量网格交集为空。再把几何验证步长缩至 0.25 Hz，九种扰动最坏 κ 分别为 100 mm 的 3.17939017 和 119 mm 的 4.69140289。

以 256 个分离测量频点为分母，119→100 mm 的名义三点达标数在吸声端由 237 增至 256，在刚壁由 211 增至 233。失配九工况中刚壁最差仍为 0，复验支持文中写明的适用边界。**接受**。原反例已关闭，V3 表格、图像及定量结论均已复现。

```sh
python study.py invert /tmp/f706-repro-v1/duct-blind-bands--f706594b80d9--p01/outgoing.csv --output original-outgoing.csv
cat original-outgoing.csv
python - <<'PY'
import numpy as np
from itertools import product
from placement import TRAIN,HELD_OUT
def by_svd(mm,freq,speed):
    ph=2j*np.pi*np.asarray(freq)[:,None]*np.array([.032,.082,mm/1000])/speed
    s=np.linalg.svd(np.stack((np.exp(ph),np.exp(-ph)),axis=-1),compute_uv=False)
    with np.errstate(divide='ignore'):
        ratios=s[:,0]/s[:,1];ratios[ratios>=1e12]=np.inf
    return ratios
r=sorted((np.max(by_svd(x,TRAIN,343)),x) for x in range(95,176))
print('winner and runner-up',r[:2],len(set(TRAIN)&set(HELD_OUT)))
for mm in [100,119]:
    fine=np.arange(600.,7000.01,.25)
    worst=max(np.max(by_svd(mm+offset,fine,speed)) for speed,offset in product([338,343,348],[-.5,0,.5]))
    print(mm,worst)
PY
```
