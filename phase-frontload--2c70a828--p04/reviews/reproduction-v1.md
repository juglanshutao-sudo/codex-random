# P04 V1 独立复现与反例评审

批次 20261202-2c70a828。独立评审人 /root/reproduction（未参与实现，Dot 未介入）。只读冻结提交 `e358a891aaf968e502d50ceb916bf5f0666e6ff8` 的 `phase-frontload--2c70a828--p04` 子树，每项从该版本的私有副本启动。运行环境 Linux x86_64，CPython 3.12.14，NumPy 2.3.5。

默认重生成八件交付物，其中七件逐字节一致。本次固定 OPENBLAS_NUM_THREADS=1，sweep.csv 的 176 行里只有 6 个 tail_energy_fraction 的末位变化，最大绝对差 1.26×10⁻²²；所有其他字段相同。计算 16 个成员的全部实际自相关滞后，比较系数即比较连续单位圆上幅度平方的 Fourier 系数，归一化的最大差为 1.91×10⁻¹⁶，所有前缀能量超额也在这个量级。独立从 WAV 静音间隔定位四段，实测前两包占比分别为 89.22647%、89.22647%、1.54926%、1.54926%。直接打开 PNG 核对 A 中首尾权重反转、B 中累计曲线在末项合并、C/D 中给出的 0.1% 阈值；此处未做主观听辨试验。对 256 点、同格无底限的两个登记半径 r=.75 和 .9999，实测系数误差各为 7.11×10⁻¹⁷ 和 1.95481%。

可识别性反例：从两个首项为正的三抽头 FIR [1,−0.2,0.1] 与 [1,0.1,−0.2] 出发，两者的最大根模分别仅为 0.316 和 0.5。在允许输入的三点网格上两组采样幅度完全一致（循环反序），尽管用四点网格比较时最大差已达 0.6。将相同的三点幅度交给 from_amplitude --length 3，输出对二者分别有 11.75% 与 29.90% 的相对误差。即便严格最小相位、已知长度、根距单位圆较远，极粗网格仍会让两个解无法由观测区分。建议在外部幅度导入说明中补充这个比“不能知道原始混合相位”更窄的边界，特别是网格长度只等于抽头数时。当前入口承诺给出估计，默认结果和 H1/H2 均复现；没有默认科学结论被推翻。本意见仅用于 V1。

## 执行与复核

本次从 Git 对象的私有副本导出。以下命令在本批仓库根目录使用独立临时目录复现；将本文末脚本保存为同级 `p04.py`。辅助产物只写临时目录。

```sh
mkdir -p /tmp/umber-reproduction-v1/P04
git archive e358a891aaf968e502d50ceb916bf5f0666e6ff8:phase-frontload--2c70a828--p04 | tar -x -C /tmp/umber-reproduction-v1/P04
cd /tmp/umber-reproduction-v1/P04
OPENBLAS_NUM_THREADS=1 python -B ../p04.py
```

原始输出：

```text
rerun 0
byte-equal amplitude.csv True
byte-equal before-after.wav True
byte-equal members.csv True
byte-equal phase-atlas.png True
byte-equal prefixes.csv True
byte-equal recovered.csv True
byte-equal summary.json True
byte-equal sweep.csv False
16 filters all 7 lags relative diff 1.90994e-16; largest prefix excess 1.90994e-16
wav (1, 2, 24000, 65088)
WAV segment onsets [10081, 23833, 37585, 51337] energy fractions [0.8922647, 0.8922647, 0.0154926, 0.0154926]
r,N 0.75 256 coefficient error 7.10543e-17
r,N 0.9999 256 coefficient error 0.0195481
3 grid distance 0 recovered [1.0170512, -0.1246937, 0.0076425] relative errors 0.11748 0.299036
4 grid distance 0.6 recovered [1.0032074, -0.1842796, 0.0967926] relative errors 0.015967 0.401083
5 grid distance 0.325605 recovered [0.9976443, -0.2010074, 0.1175431] relative errors 0.017302 0.426999
16 grid distance 0.6 recovered [1.0, -0.2, 0.1] relative errors 0.0 0.414039
max root radii 0.316228 0.5
differing sweep fields (count, max absolute) {'tail_energy_fraction': (6, 1.257314531080602e-22)}
```

独立复核脚本：

```python
import os,subprocess,sys,csv,pathlib,wave,json,collections,math
import numpy as np
p=pathlib.Path.cwd()
def cli(*args):
 return subprocess.run([sys.executable,'-B',*args],capture_output=True,text=True,env={**os.environ,'MPLCONFIGDIR':str(p/'mpl')})
s=cli('experiment.py','--out','rerun');s.check_returncode();print('rerun',s.returncode)
for f in sorted((p/'rerun').iterdir()):
 print('byte-equal',f.name,f.read_bytes()==(p/'results'/f.name).read_bytes())
tab=collections.defaultdict(list)
with open('rerun/prefixes.csv') as f:
 for r in csv.DictReader(f):tab[int(r['mask'])].append(float(r['h']))
# Exact magnitude equality at all frequencies follows if all real autocorrelation lags agree.
def ac(h):return [math.fsum(x*y for x,y in zip(h,h[j:])) for j in range(len(h))]
a=np.array(ac(tab[0])); acerr=prefix=0
for h in tab.values():
 acerr=max(acerr,np.max(np.abs(ac(h)-a))/a[0])
 prefix=max(prefix,max((np.cumsum(np.square(h))-np.cumsum(np.square(tab[0])))/a[0]))
print('16 filters all 7 lags relative diff %.6g; largest prefix excess %.6g'%(acerr,prefix))
with wave.open('rerun/before-after.wav','rb') as w:
 pcm=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype('float64')
 print('wav',w.getparams()[:4])
# Recover the four passages from silence directly.
idx=np.flatnonzero(pcm); groups=np.split(idx,np.where(np.diff(idx)>1000)[0]+1)
fracs=[]
for g in groups:
 x=pcm[g[0]:g[-1]+1]
 fracs.append((x[:2*576]@x[:2*576])/(x@x))
print('WAV segment onsets',[int(g[0]) for g in groups],'energy fractions',np.round(fracs,7).tolist())
with open('rerun/sweep.csv') as f:
 for r in csv.DictReader(f):
  if r['N']=='256' and r['bin_offset']=='0.0' and r['floor']=='0.0' and r['radius'] in ('0.75','0.9999'):
   truth=np.array([1,-2*float(r['radius'])*math.cos(math.pi/4),float(r['radius'])**2])
   hh=np.array([float(r[k]) for k in ['h0','h1','h2']]); print('r,N',r['radius'],256,'coefficient error',format(np.linalg.norm(hh-truth)/np.linalg.norm(truth),'.6g'))
# Two genuine minimum-phase 3-tap filters, indistinguishable on 3 bins.
h1=np.array([1.,-.2,.1]); h2=np.array([1.,.1,-.2])
for n in [3,4,5,16]:
 a1,a2=(np.abs(np.fft.fft(h,n)) for h in (h1,h2))
 with open('independent.csv','w') as f:
  out=csv.writer(f);out.writerow(['bin','amplitude']);out.writerows(enumerate(a1))
 s=cli('from_amplitude.py','independent.csv','--length','3');s.check_returncode()
 got=np.array([float(r['recovered']) for r in csv.DictReader(s.stdout.splitlines())])
 print(n,'grid distance %.7g'%max(abs(a1-a2)),'recovered',np.round(got,7).tolist(),'relative errors',*[round(np.linalg.norm(got-h)/np.linalg.norm(h),6) for h in (h1,h2)])
print('max root radii',*[round(max(abs(np.roots(h))),6) for h in (h1,h2)])
with open('rerun/sweep.csv') as f,open('results/sweep.csv') as g:
 diff=collections.defaultdict(list)
 for a,b in zip(csv.DictReader(f),csv.DictReader(g),strict=True):
  for k in a:
   if a[k]!=b[k]:diff[k].append(abs(float(a[k])-float(b[k])))
 print('differing sweep fields (count, max absolute)',{k:(len(v),max(v)) for k,v in diff.items()})
```
