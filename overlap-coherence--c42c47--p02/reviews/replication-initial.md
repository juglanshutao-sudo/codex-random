# 初审 · 单频相干的零假设与频格边界

在 Linux x86_64、Python 3.12.14 上，以 /root/research_replication 身份从 `a9b4dc391091ad687d845d48fda7cfa3f146d5f5` 的 Git 对象逐文件提取 overlap-coherence--c42c47--p02 至新建临时目录。设置 `OPENBLAS_NUM_THREADS=1`。数值环境为 NumPy 2.3.5、SciPy 1.17.0，绘图使用 Matplotlib 3.10.8。以下是可在仓库根执行的取样命令，此后所有命令均在临时副本运行。

```sh
repo=$PWD
project=overlap-coherence--c42c47--p02
rev=a9b4dc391091ad687d845d48fda7cfa3f146d5f5
trial=$(mktemp -d)
git ls-tree -r "$rev" -- "$project" | while read -r mode kind oid file; do
    mkdir -p "$trial/$(dirname "$file")"
    git -C "$repo" cat-file blob "$oid" > "$trial/$file"
done
cd "$trial/$project"
export OPENBLAS_NUM_THREADS=1 MPLCONFIGDIR="$trial/mpl" MPLBACKEND=Agg
```

## 冻结数据复现

```sh
python coherence_lab.py study --out rerun
cmp results/formal/summary.csv rerun/summary.csv
cmp <(gzip -dc results/formal/trials.csv.gz) <(gzip -dc rerun/trials.csv.gz)
python verify.py
python coherence_lab.py measure examples/pair.csv --bin 32
```

解压逐行数据和汇总表皆逐字节相同。45,056 个条件观测得到白噪声 75% 重叠 883/175、AR(.98) 第 1 格 1574/596、短窗 K=2 时 386/4（原规则/校正规则，各 4,096 次）。作者的 SciPy 全频对照最大误差 8.88e−16；偶数段长 64 的第 32 格被 CLI 以退出码 2 拒绝。

## 不重叠白噪声的奇数窗边界

设 L=63，最高正频格为 31，四段完全不重叠。即使原始信号是独立白噪声，用实信号乘窗后，复系数也可能不圆对称。可直接用 |Σw² exp(−4πibj/L)|/Σw² 检验圆对称假设。独立实现通过正弦、余弦直接投影，各行复用相同的 16,384 对白噪声记录，未调用项目的窗或 FFT。95% Wilson 区间按单行计算。

| 窗 | 频格 | 非圆对称系数 | 超限数 | 超限率 | 95% 区间 |
|---|---:|---:|---:|---:|---:|
| 矩形 | 1 | 0 | 850 | 5.188% | 4.859–5.538% |
| 矩形 | 8 | 0 | 829 | 5.060% | 4.735–5.406% |
| 矩形 | 31 | 0 | 834 | 5.090% | 4.764–5.438% |
| 周期 Hann | 1 | 1/6 | 810 | 4.944% | 4.622–5.286% |
| 周期 Hann | 8 | 0 | 822 | 5.017% | 4.693–5.362% |
| 周期 Hann | 31 | 2/3 | 923 | 5.634% | 5.291–5.997% |

```sh
python - <<'PY'
import numpy as np
from scipy.stats import binomtest
from math import pi
L=63
windows=[('box',np.ones(L)),('hann',np.sin(pi*np.arange(L)/L)**2)]
freqs=(1,8,31)
rng=np.random.default_rng(64037)
K=4
threshold=1-.05**(1/(K-1))
weights=np.array([w*np.exp(-2j*pi*b*np.arange(L)/L) for _,w in windows for b in freqs])
count=np.zeros(6,dtype=int)
for _ in range(128):
    a=rng.normal(size=(128,2,K,L))
    f=a@weights.T
    x,y=f[:,0],f[:,1]
    m=abs((x.conj()*y).sum(axis=1))**2/((abs(x)**2).sum(axis=1)*(abs(y)**2).sum(axis=1))
    count+=(m>threshold).sum(axis=0)
for i,(name,w) in enumerate(windows):
    for j,b in enumerate(freqs):
        rho=abs(np.sum(w*w*np.exp(-4j*pi*b*np.arange(L)/L)))/sum(w*w)
        c=count[3*i+j]
        bound=binomtest(c,16384).proportion_ci(method='wilson')
        print(name,b,round(rho,5),c,round(c/16384,5),round(bound.low,5),round(bound.high,5))
print('theoretical',threshold)
PY
```

K=4 时两条阈值均为 0.6315968501359612。在 Hann 第 31 格上，5% 在实测区间外，整段区间仍处于原计划容差 3.5–6.5% 之内。用第二个种子走作者的入口得到 978/16384（5.969%），两条规则完全重合。再以负 AR 系数 −.98、原作者偶数几何和新种子测试，靠 Nyquist 的第 31 格校正后 547/4096（13.35%），靠 DC 的第 1 格为 155/4096（3.78%）。后一组对照说明原有色反例可随谱峰移动到高频端。

```sh
python coherence_lab.py simulate --n 252 --length 63 --hop 63 --bin 31 --trials 16384 --seed 728201 --out odd
python coherence_lab.py simulate --n 256 --length 64 --hop 16 --bin 31 --trials 4096 --phi -.98 --seed 728201 --out near
python coherence_lab.py simulate --n 256 --length 64 --hop 16 --bin 1 --trials 4096 --phi -.98 --seed 728201 --out away
```

## 判断和验收

正式单频结果通过复现。建议 V3 输出给定窗和频格对白噪声复系数的非圆对称系数，并补一组奇数长独立段对照与负 AR 对照。可验的标准为在上列矩形和 Hann 末格分别算得 0 与 2/3（误差 <1e−12），相同种子重现表中计数，公开区分名义水平和原协议容差。Welch 的移窗计数给出方差匹配，Gallet/Julien 的白噪声重叠设计可复验误报，SciPy 给出频谱估计对照；这三项都没有赋予任意窗型、频格一个通用的精确尾概率。
