# P04 V3 独立复现与反例终验

冻结提交 `30ffe1d2889d468797a91d27114b025ea74fcb65`。批次 20261202-2c70a828。评审人 /root/reproduction，没有参与项目实现。由审查取件脚本从指定提交读取 `phase-frontload--2c70a828--p04` 的文件，所有复算在独立临时目录进行。环境为 Linux x86_64，CPython 3.12.14、NumPy 2.3.5、mpmath 1.3.0、Matplotlib 3.10.8，BLAS 固定单线程。

终验通过。原始三点同谱反例仍成立，倒谱入口对两个不同真值的误差分别为 11.748% 和 29.904%。three-tap 在 N=3 对原有两组与两组新建的实系数三抽头输入都以退出码 2 报告欠定。从直接多项式取样生成全新 CSV，比较 N=4、5、31 的奇偶网格；四种 FIR 在这些网格上都能恢复，最大相对系数误差 5.75×10⁻¹⁶ 以内。对发布的同一 256 点幅度输入，倒谱和代数入口分别报告最大根模 1.027912 和 0.999900。独立从输出三系数求根，在 88 个无底限扫参中找出 18 个圆外倒谱结果。代数方法的表内最大系数误差为 2.642×10⁻¹²。

V3 整包 11 件中 10 件逐字节一致。固定单线程运行时 sweep.csv 的六个尾能量值末位有差，最大绝对差 1.26×10⁻²²；另 176 行的其他列一致。实际打开输出 PNG 查阅 A/B 的前缀差和 C 中同网格两法误差曲线。独立定位 WAV 四个敲击段，前两包能量占比分别为 89.22647%、89.22647%、1.54926%、1.54926%。本终验检查声学数据，没有举行主观听辨试验。能量结论适用于已定义的反射族；代数重建适用于声明的准确、完整、未截平的实三抽头幅度及可分辨的系数，在 N=3 无法唯一确认解。

## 重放命令

下列命令在本批次环境中执行。将 [V1 独立评审](reproduction-v1.md) 末尾的 Python 脚本保存为 `baseline.py`，将本文末脚本保存为 `final.py`，均放在取出的项目目录。请选用新的临时目录，使新输出目录尚不存在。

```sh
python /tmp/umber-extract.py 30ffe1d2889d468797a91d27114b025ea74fcb65 phase-frontload--2c70a828--p04 /tmp/umber-reproduction-v3/P04
cd /tmp/umber-reproduction-v3/P04
OPENBLAS_NUM_THREADS=1 python -B baseline.py
OPENBLAS_NUM_THREADS=1 python -B final.py
```

## 原复核程序在 V3 上的实际输出

```text
rerun 0
byte-equal ambiguity.csv True
byte-equal ambiguous-3.csv True
byte-equal amplitude.csv True
byte-equal before-after.wav True
byte-equal matched-256.csv True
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

## V3 专项复核的实际输出

```text
old_A 3 2 from_amplitude: three samples cannot identify a general real three-tap minimum-phase FIR
old_A 4 0
old_A 5 8.126e-17
old_A 31 8.5656e-17
old_B 3 2 from_amplitude: three samples cannot identify a general real three-tap minimum-phase FIR
old_B 4 1.4587e-16
old_B 5 2.027e-16
old_B 31 2.5589e-16
real-negative-roots 3 2 from_amplitude: three samples cannot identify a general real three-tap minimum-phase FIR
real-negative-roots 4 1.6528e-16
real-negative-roots 5 5.7418e-16
real-negative-roots 31 1.6276e-16
complex-moderate 3 2 from_amplitude: three samples cannot identify a general real three-tap minimum-phase FIR
complex-moderate 4 2.2343e-16
complex-moderate 5 2.5597e-16
complex-moderate 31 1.6285e-16
results/ambiguous-3.csv three-tap exit 2 from_amplitude: three samples cannot identify a general real three-tap minimum-phase FIR
results/matched-256.csv cepstrum exit 0 estimated FIR: max root radius 1.02791204819 (outside)
results/matched-256.csv three-tap exit 0 three-tap relative grid residual 6.90212e-13 / estimated FIR: max root radius 0.999899999998 (inside)
outside / total 18 88 worst three-tap rel 2.641452144644983e-12
```

## V3 专项复核代码

```python
import csv,io,subprocess,sys,pathlib,cmath,math,numpy as np
def call(file,method):
 return subprocess.run([sys.executable,'-B','from_amplitude.py',file,'--length','3','--method',method],text=True,capture_output=True)
def values(res):
 res.check_returncode();return np.array([float(x['recovered']) for x in csv.DictReader(io.StringIO(res.stdout))])
for name,h in [('old_A',[1,-.2,.1]),('old_B',[1,.1,-.2]),('real-negative-roots',[.75,.6,.09]),('complex-moderate',[1.3,-.42,.33])]:
 for n in (3,4,5,31):
  with open('new-amplitude.csv','w') as stream:
   w=csv.writer(stream);w.writerow(('bin','amplitude'))
   for j in range(n):
    z=cmath.exp(-2j*math.pi*j/n);w.writerow((j,abs(h[0]+h[1]*z+h[2]*z*z)))
  res=call('new-amplitude.csv','three-tap')
  if n==3:assert res.returncode==2;print(name,n,res.returncode,res.stderr.strip());continue
  err=np.linalg.norm(values(res)-h)/np.linalg.norm(h);assert err<1e-12;print(name,n,format(err,'.5g'))
for f,method in [('results/ambiguous-3.csv','three-tap'),('results/matched-256.csv','cepstrum'),('results/matched-256.csv','three-tap')]:
 res=call(f,method);print(f,method,'exit',res.returncode,res.stderr.strip().replace('\n',' / '))
with open('rerun/sweep.csv') as f:
 rows=[r for r in csv.DictReader(f) if float(r['floor'])==0]
 rr=[max(abs(np.roots([float(r[k]) for k in ['h0','h1','h2']]))) for r in rows]
 print('outside / total',sum(v>1+1e-10 for v in rr),len(rr),'worst three-tap rel',max(float(r['algebraic_error']) for r in rows))
```
