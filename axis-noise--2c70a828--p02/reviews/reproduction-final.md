# P02 V3 独立复现与反例终验

冻结提交 `a685db32b57cef9dcde4d380919c4e6f38989e96`。批次 20261202-2c70a828。评审人 /root/reproduction，没有参与项目实现。由审查取件脚本从指定提交读取 `axis-noise--2c70a828--p02` 的文件，所有复算在独立临时目录进行。环境为 Linux x86_64，CPython 3.12.14、NumPy 2.3.5、mpmath 1.3.0、Matplotlib 3.10.8，BLAS 固定单线程。

终验通过。默认批次五个文件逐字节重现，独立白化特征分解核对 17,280 个斜率，最大绝对差 5.33×10⁻¹⁵。旧 PCG64／SVD 反例仍成立。对新增研究，用 study 重新生成种子 8 和弱信号两批共 14,880 次观测，risk 结果与冻结 CSV 的所有行相同。独立从逐次损失重算胜场、最大损失、删除该项后的均值；重放第 82、207 次的原始观测并白化做 SVD。n=24、正斜率种子 8 层赢 219/240 次，但平均差为 +0.941496；删除第 82 次才变为 −0.455114。弱信号 n=3、β=1.5 层赢 1,635/3,000 次，平均差仍为 +3.068147。

两种子在注册高横轴噪声条件下的原结论，以及定向选取的失败种子、小样本与弱斜率反例均可重放。结果描述给定模型和所生成的有限仿真；按失败筛出的种子不能估计失败率，实际仪器的方差比仍需独立获得。

## 重放命令

下列命令在本批次环境中执行。将 [V1 独立评审](reproduction-v1.md) 末尾的 Python 脚本保存为 `baseline.py`，将本文末脚本保存为 `final.py`，均放在取出的项目目录。请选用新的临时目录，使新输出目录尚不存在。

```sh
python /tmp/umber-extract.py a685db32b57cef9dcde4d380919c4e6f38989e96 axis-noise--2c70a828--p02 /tmp/umber-reproduction-v3/P02
cd /tmp/umber-reproduction-v3/P02
OPENBLAS_NUM_THREADS=1 python -B baseline.py
OPENBLAS_NUM_THREADS=1 python -B final.py
```

## 原复核程序在 V3 上的实际输出

```text
/tmp/umber-reproduction-v3/P02/rerun/report.md
byte-equal counterexample.csv True
byte-equal design.json True
byte-equal report.md True
byte-equal summary.csv True
byte-equal trials.csv.gz True
archived cols checked 17280 max abs diff 5.3291e-15
PCG64 620124 24 1.5 MAE_D MAE_O delta wins 0.53018 0.85818 -0.32799 0.899
PCG64 620124 24 -1.5 MAE_D MAE_O delta wins 0.48476 0.85823 -0.37347 0.89767
PCG64 620124 160 1.5 MAE_D MAE_O delta wins 0.1267 0.85239 -0.72569 1.0
PCG64 620124 160 -1.5 MAE_D MAE_O delta wins 0.12824 0.85413 -0.72588 0.99967
PCG64 620124 3 1.5 MAE_D MAE_O delta wins 8.63197 1.29348 7.33849 0.535
PCG64 620124 24 0.1 MAE_D MAE_O delta wins 0.40413 0.08891 0.31522 0.24
```

## V3 专项复核的实际输出

```text
seed8 trials 2880 risk equal True
n,beta 24 -1.5 wins 215 delta 5.384202 worst 207 drop one -0.461903
n,beta 24 1.5 wins 219 delta 0.941496 worst 82 drop one -0.455114
n,beta 160 -1.5 wins 240 delta -0.718226 worst 186 drop one -0.720276
n,beta 160 1.5 wins 240 delta -0.741536 worst 108 drop one -0.742962
weak-signal trials 12000 risk equal True
n,beta 3 0.1 wins 300 delta 1.329577 worst 194 drop one 1.056906
n,beta 3 1.5 wins 1635 delta 3.068147 worst 1944 drop one 2.388934
n,beta 24 0.1 wins 733 delta 0.365464 worst 1658 drop one 0.296169
n,beta 24 1.5 wins 2713 delta -0.413204 worst 888 drop one -0.430268
82 fit -334.7322964 SVD abs diff 1e-11
207 fit 1402.6038027 SVD abs diff 1.237e-10
```

## V3 专项复核代码

```python
import subprocess,sys,gzip,csv,io,json,pathlib,numpy as np
P=pathlib.Path
def call(*args):
 return subprocess.run([sys.executable,'-B','axis_noise.py',*args],capture_output=True,text=True,check=True).stdout
for case in ('seed8','weak-signal'):
 out='final-'+case;call('study','--design','evidence/v3/'+case+'.json','--out',out)
 risk=call('risk',out)
 assert risk.splitlines()==P('evidence/v3/'+case+'-risk.csv').read_text().splitlines()
 with gzip.open(P(out)/'trials.csv.gz','rt') as f:rr=list(csv.DictReader(f))
 print(case,'trials',len(rr),'risk equal',True)
 for r in csv.DictReader(io.StringIO(risk)):
  if float(r['sx'])!=1.15:continue
  rows=[t for t in rr if all(float(r[k])==float(t[k]) for k in ('seed','n','beta','sx','sy'))]
  vals=np.array([abs(float(x['deming_x1'])-float(r['beta']))-abs(float(x['ols'])-float(r['beta'])) for x in rows])
  j=vals.argmax();assert int(rows[j]['trial'])==int(r['worst_trial']) and abs(np.delete(vals,j).mean()-float(r['delta_without_worst']))<1e-10
  print('n,beta',r['n'],r['beta'],'wins',sum(vals<0),'delta',round(vals.mean(),6),'worst',r['worst_trial'],'drop one',round(np.delete(vals,j).mean(),6))
for b,i in [('1.5','82'),('-1.5','207')]:
 f=P('final-'+i+'.csv');f.write_text(call('replay','--seed','8','--n','24','--beta',b,'--sx','1.15','--sy','.65','--trial',i))
 r=json.loads(call('fit',str(f),'--ratio',str((.65/1.15)**2)))
 obs=np.genfromtxt(f,names=True,delimiter=',');z=np.column_stack((obs['x'],obs['y']*1.15/.65));_,_,v=np.linalg.svd(z-z.mean(axis=0),full_matrices=False)
 b0=v[0,1]/v[0,0]*.65/1.15
 print(i,'fit',round(r['deming']['slope'],7),'SVD abs diff',format(abs(r['deming']['slope']-b0),'.4g'))
```
