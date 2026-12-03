# P01 独立复现与反例评审 C · 终审

共同冻结提交 `205a1328ba2c4fd500931e969853110ac04c05fa`，项目 tree `e2c8ae229e2a447031b07edf95c6a219c8d13a14`。逐项读取 V1 三份评审，再归档对应子树到独立临时目录。实际环境为 Linux 6.18.64 x86_64、Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8、mpmath 1.3.0，使用已安装依赖。

## 复现命令

```sh
project=contact-pulse--b32bae--p01
scratch=$(mktemp -d)
git archive --prefix="$project/" 205a1328ba2c4fd500931e969853110ac04c05fa:"$project" | tar -xf - -C "$scratch"
cd "$scratch/$project"
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg
export MPLCONFIGDIR="$scratch/mpl" XDG_CACHE_HOME="$scratch/cache"
python v0.py > ../p01-v0.json
python experiment.py --config example.json --out results
python verify.py --evidence results -v
python experiment.py --fit evidence/sample_trace.csv --side cross --stage transient --out refit
python experiment.py --fit evidence/revisions/one_capture.csv --stage plateau --side cross --out grouped-fit
python review_experiment.py --out review-results
```

## 实际结果和判定

**通过。** 9 项回归通过，正常入口的 18 个文件及修订实验的 6 个 CSV 与冻结版逐字节相同。V0 标准输出亦相同。默认热流 250 W/m² 的两种瞬态闭区间中位宽 0.0009546931620 / 0.0007938569807 m²·K/W；8 W/m² 的两种方案各仅 4/40 个双端点。外部样例恢复 R=0.0037050817、B=0.0082116784。查看两张实绘 PNG，残差长谷、闭合轮廓及两条升温曲线可辨。SHA-256 前 16 位分别为 `3c4c3baad62d9638`、`ebff55b0af8cb1ff`。

外部数据入口接受只含拟合字段、模拟真值在搜索窗外、模拟真值在窗内三种配置，三次结果都为 R=0.0005、B=0.003、区间 [0.0002782553881, 0.0007217446119]。V1 的同一对读数复制 2 或 16 次，给出相同 unit_id 后均得到宽度 0.0017739568952；按行处理则分别为 0.0012543769501、0.0004434892242。闭式单次采集噪声实验的两种实际覆盖为 955/1000、384/1000，对应理论值 95%、37.586%。

独立检验在三种新网格、非默认热流及材料接触热阻下直接建立带常数强迫的增广热网络矩阵，用矩阵指数推进每个单元温度，再分别从端部热流恢复表面与半格温度。6×3×2×3=108 次探头比较最大差 7.10×10⁻¹³ K。另用三组均值不同的采集，以 19/1/5 及 1/1/1 两组行数从最小外部配置重建。R≈0.0041、B≈0.0083666667、R 区间 [0.003693573615,0.004506426386] 均与三个独立单位的闭式均值差一致。数值验证针对半离散方程；真实接触探头的热惰性、同一单位内的时间相关结构及独立单位噪声标准差仍需独立标定。

## 独立计算与对照输入

在上述临时项目目录继续运行，使用前面命令生成的数据。

```sh
PYTHONPATH=. python - <<'PY'
import json,csv,subprocess
from pathlib import Path
import numpy as np
from scipy.linalg import expm
from thermal import Slab
from statistics import NormalDist
c=json.load(open('example.json')); q=315.; r=.0008
maxerr=0
for n in (3,9,18):
 h=np.repeat(np.array(c['thickness_m'])/n,n); k=np.repeat(c['conductivity_W_mK'],n); m=h*np.repeat(c['capacity_J_m3K'],n); half=h/(2*k)
 g=1/(half[1:]+half[:-1]+r*(np.arange(2*n-1)==n-1)); L=sum(c['thickness_m'])
 x=np.array([0,.37*h[0]/2,h[0]/2,L-h[-1]/2,L-.43*h[-1]/2,L])
 for B in (0.,.0017):
  N=2*n; mat=np.zeros((N+1,N+1)); mat[0,-1]=q/m[0]
  for i,gi in enumerate(g):
   mat[i,i]-=gi/m[i];mat[i,i+1]+=gi/m[i]
   mat[i+1,i]+=gi/m[i+1];mat[i+1,i+1]-=gi/m[i+1]
  mat[-2,-2]-=1/((B+half[-1])*m[-1])
  time=(.7,30.,411.); ans=Slab(c,n,x,time).response(r,B,q)
  for j,s in enumerate(time):
   a=(expm(s*mat)[:,-1])[:-1]; heat=a[0]+q*half[0];flux=a[-1]/(B+half[-1]);cool=B*flux
   want=np.array([heat,heat-q*x[1]/k[0],a[0],a[-1],cool+flux*(L-x[-2])/k[-1],cool])
   maxerr=max(maxerr,abs(want-ans[j]).max());assert np.allclose(want,ans[j],atol=1e-10,rtol=1e-10)
print('face_max_abs',maxerr,'six probes x three times x two B x three grids')
unit=[(.0048,.0077,19),(.0032,.0084,1),(.0043,.009,5)]
def temps(r,b):return (q*((.012-.004)/1.8+r+.018/3+b),q*((.03-.016)/3+b))
small={k:c[k] for k in ('thickness_m','conductivity_W_mK','capacity_J_m3K','sigma_K','cross_probes_m','cells_per_layer','R_search_max')};small['flux_W_m2']=q
p=Path('../p01-config.json');p.write_text(json.dumps(small))
for tag,counts in [('uneven',[z[2] for z in unit]),('unit',[1,1,1])]:
 with open('../p01-'+tag+'.csv','w') as f:
  w=csv.writer(f);w.writerow(['unit_id','probe1_K','probe2_K'])
  for i,((r,b,_),n) in enumerate(zip(unit,counts)):w.writerows([(f'run-{i}',*temps(r,b))]*n)
 out=json.loads(subprocess.check_output(['python','experiment.py','--fit','../p01-'+tag+'.csv','--config',p,'--side','cross','--stage','plateau','--out','../p01-'+tag]))
 print(tag,out['measurement']['raw_rows'],out['measurement']['independent_units'],*[out[k] for k in ('R_fit_m2K_W','B_fit_m2K_W','low_m2K_W','high_m2K_W')])
 want=np.mean([z[0] for z in unit]);rad=NormalDist().inv_cdf(.975)*.08*np.sqrt(2/3)/q
 assert abs(out['low_m2K_W']-(want-rad))<1e-11 and abs(out['high_m2K_W']-(want+rad))<1e-11
PY
```
