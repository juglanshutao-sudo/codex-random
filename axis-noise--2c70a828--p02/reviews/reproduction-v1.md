# P02 V1 独立复现与反例评审

批次 20261202-2c70a828。独立评审人 /root/reproduction（未参与实现，Dot 未介入）。只读冻结提交 `2108ff8349083486e9cf0bc84095e2dcd0e10019` 的 `axis-noise--2c70a828--p02` 子树，每项从该版本的私有副本启动。运行环境 Linux x86_64，CPython 3.12.14，NumPy 2.3.5。

冻结包的 5 个交付文件逐字节重现。独立用 NumPy 对白化的 2×2 样本矩阵作特征分解，逐次核对 5,760 次重复的三种 Deming 斜率，最大绝对差为 5.33×10⁻¹⁵。再用独立的 PCG64 抽样、直接对白化后的成对观测作 SVD，以每层 3,000 次重复核对高噪声 sx=1.15、sy=0.65。在两个注册样本量和两个符号下，真比拟合 MAE 均较小。

反例：同一高噪声条件，n=3、β=1.5 时真比拟合胜率为 53.5%，MAE 却达 8.632，OLS 为 1.293；n=24、β=0.1 时真比拟合 MAE 为 0.404，OLS 为 0.089。高噪声本身不足以决定损失排序。原文已限于所登记的有限重复。这两个可输入的参数组合是外推边界，没有推翻原先的四层判决。未发现登记条件下的复现缺陷；建议讲义用这些例子解释胜率与 MAE 何时会给出相反选择。审查结论限 V1。

## 执行与复核

本次从 Git 对象的私有副本导出。以下命令在本批仓库根目录使用独立临时目录复现；将本文末脚本保存为同级 `p02.py`。辅助产物只写临时目录。

```sh
mkdir -p /tmp/umber-reproduction-v1/P02
git archive 2108ff8349083486e9cf0bc84095e2dcd0e10019:axis-noise--2c70a828--p02 | tar -x -C /tmp/umber-reproduction-v1/P02
cd /tmp/umber-reproduction-v1/P02
OPENBLAS_NUM_THREADS=1 python -B ../p02.py
```

原始输出：

```text
/tmp/umber-reproduction-v1/P02/rerun/report.md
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

独立复核脚本：

```python
import csv, gzip, pathlib, numpy as np, subprocess, sys
p=pathlib.Path.cwd()
out=p/'rerun'
subprocess.run([sys.executable,'-B','axis_noise.py','study','--out',str(out)],check=True)
for f in sorted(out.iterdir()):
 print("byte-equal",f.name,f.read_bytes()==(p/'evidence/registered'/f.name).read_bytes())
with gzip.open(out/'trials.csv.gz','rt') as f:
 rows=list(csv.DictReader(f))
peaks=[]
for row in rows:
 sx,sy=map(float,(row['sx'],row['sy']))
 vals=[]
 for fac in [.25,1,4]:
  scale=sy/sx*np.sqrt(fac)
  a,c,b=map(float,(row['xx'],row['xy'],row['yy']))
  _,vec=np.linalg.eigh([[a,c/scale],[c/scale,b/scale**2]])
  slope=scale*vec[1,-1]/vec[0,-1]
  vals.append(abs(slope-float(row[f'deming_x{fac}'])))
 peaks+=vals
print('archived cols checked',len(peaks),'max abs diff',format(max(peaks),'.5g'))
for n,beta in [(24,1.5),(24,-1.5),(160,1.5),(160,-1.5),(3,1.5),(24,.1)]:
 u=np.random.default_rng(620124).standard_normal((3000,n,3))
 x=u[:,:,0]+1.15*u[:,:,1]
 y=2+beta*u[:,:,0]+.65*u[:,:,2]
 z=np.stack((x,y*1.15/.65),axis=-1);z-=z.mean(axis=1,keepdims=True)
 _,s,v=np.linalg.svd(z,full_matrices=False)
 d=.65/1.15*v[:,0,1]/v[:,0,0]
 o=.65/1.15*(z[:,:,0]*z[:,:,1]).sum(axis=1)/(z[:,:,0]**2).sum(axis=1)
 delta=np.abs(d-beta)-np.abs(o-beta)
 print('PCG64',620124,n,beta,'MAE_D MAE_O delta wins',*[round(x,5) for x in [np.abs(d-beta).mean(),np.abs(o-beta).mean(),delta.mean(),(delta<0).mean()]])
```
