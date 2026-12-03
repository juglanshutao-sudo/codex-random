# 方法评审 B · P02 看不见的谐波

任务 20261202-cfd2505b6a，项目 `roundness-nulls--cfd2505b6a--p02`。受审冻结提交 `8de0b93d19d08f48dda724b30db2a05c6059eef5`。评审者 research_method，未参与实现。Linux x86_64，CPython 3.12.14, NumPy 2.3.5。从指定 Git 树提取文件，在独立临时目录内运行。

## 合成轮廓重建通过，最弱频阶表遗漏并列

从安装角之差的正弦得到单位权重，逐项重算 483 个候选最弱增益，全部在 10⁻¹² 内吻合。用 raw-example.csv 的三个原始通道直接对 256 点做复指数求和，逐阶解三未知复线性方程，再在角域重建并求 RMS。73100 号、σ=0.06 µm、误装界 0.30° 时，等距、近盲、偏置、选角四组保留 4、7、11、11 阶，得到 0.013686、0.307550、0.065265、0.056647 µm，与逐次 CSV 一致。

各布局共享轮廓、噪声、误装抽样，选角只用几何；比较偏置与选角时频带完全重合。与等距或近盲比较应使用共同四阶，并同时报告覆盖。无误装时选角优于偏置 21/24，有误装时为 18/24，配对改善中位数分别为 0.005319 和 0.010943 µm。两种设计的所有种子各自重用同一标准噪声，推断比较的单位为 24 个配对种子。解析噪声与可辨识性的结果依赖同步、线性、小位移共同平移模型，不含安装装置实测。

**待修。** 在 10⁻¹² 容差下，123/483 个候选同时有多个最弱阶。四种最优布局都受 8、10 阶共同限制，CSV 因浮点比较将三组写为 8、一组写为 10。建议输出并列清单和比较容差；在原有留出效果旁报告配对胜数以交代特定轮廓上出现的反向结果。

## 复验命令

从上述版本的项目根目录运行。代码读已冻结的原始表。

```sh
python - <<'PY'
import csv,statistics as s,numpy as np
N=256; K=np.arange(2,13)
def gain(a,b):
 p=np.deg2rad([0,a,b]);u=np.array([np.sin(p[2]-p[1]),-np.sin(p[2]),np.sin(p[1])]);return abs(np.exp(1j*np.outer(K,p))@u/np.linalg.norm(u))
rows=list(csv.DictReader(open('evidence/angle-grid.csv'))); n=0
for r in rows:
 a,b=map(int,[r['probe_B_deg'],r['probe_C_deg']]);v=gain(a,b);assert abs(v.min()-float(r['min_gain']))<1e-12;n+=sum(abs(v-v.min())<1e-12)>1
print('candidates,multiple limiting orders',len(rows),n,'winner',K[abs(gain(60,200)-gain(60,200).min())<1e-12])
read=lambda f:list(csv.DictReader(open('evidence/'+f)))
raw=read('raw-example.csv'); trials=read('held-out.csv')
rng=np.random.default_rng(73100);coeff=rng.uniform(.25,1.1,11)*np.exp(1j*rng.uniform(-np.pi,np.pi,11));t=np.arange(N)*2*np.pi/N
for name,angles in (('equal',[0,120,240]),('near',[0,119,240]),('offset',[0,110,245]),('grid',[0,60,200])):
 p=np.deg2rad(angles); X=np.array([[float(i[col]) for col in ('A_um','B_um','C_um')] for i in raw if i['layout']==name]); spectral=np.exp(-1j*np.outer(K,t))@X*2/N; G=gain(*angles[1:]); use=G>=.08
 est=np.array([np.linalg.solve(np.column_stack((np.exp(1j*k*p),np.cos(p),np.sin(p))),obs)[0] for k,obs in zip(K[use],spectral[use])]); wave=np.real(np.exp(1j*np.outer(t,K[use]))@(est-coeff[use])); measured=np.sqrt(np.mean(wave**2))
 target=next(r for r in trials if (r['layout'],r['seed'],r['sigma_um'],r['jitter_bound_deg'])==(name,'73100','0.06','0.3'))
 assert abs(measured-float(target['reported_subspace_rmse_um']))<1e-12
 print(name,sum(use),float(measured))
for jitter in ['0.0','0.3']:
 d={nm:{r['seed']:float(r['reported_subspace_rmse_um']) for r in trials if (r['layout'],r['sigma_um'],r['jitter_bound_deg'])==(nm,'0.06',jitter)} for nm in ('grid','offset')}
 dif=[x-d['grid'][k] for k,x in d['offset'].items()]; print('pairs',jitter,sum(x>0 for x in dif),s.median(dif))
PY
```
