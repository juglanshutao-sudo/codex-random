# P03 · R3 独立数值复现审查

目标为 轮廓和表面误差实验的重建。项目目录 `outline-budget--891262b57f--p03`。目标提交 `74ea478bdad97accb4a305ea9beda310ea3e3da7`。审查人 `/root/review_reproduction`，未参与项目实现。环境为Linux x86_64，CPython 3.12.14，NumPy 2.3.5，SciPy 1.17.0，OPENBLAS_NUM_THREADS=1，G++ 14.2.0，Pillow 13.0.0。

**审查判定：通过本次科学复现范围。**

对部分克隆执行普通 git archive 时缺少一个非本项目对象，改从该提交的 git ls-tree -rz 清单读取每个具名原始 blob，用 Git 对象的 SHA-1 格式逐一验明后写入临时目录，再在那里运行。四项目共核验 65 个 blob。此过程未读取其他提交或从网络补充缺失源码。

阅读 PROTOCOL.md、silhouette.py 的相机、抽样、误差、分组、归约与统计，以及 geom.cpp 的光栅和点到三角形距离实现。运行 `OPENBLAS_NUM_THREADS=1 python -B silhouette.py bench --out rerun` 和 `OPENBLAS_NUM_THREADS=1 python -B -m unittest -v`，10 项测试通过。新旧 views.csv、meshes.csv、protocol.json、result.json 逐字节相同；两个 geometry.zip 解包后所有 112 个具名成员逐字节相同。ZIP 封装本身含文件写入时刻。视点表 3,840 行（含两种分辨率），网格表 128 行，128 行的同一网格轮廓自比较均为 0，128 行实际面数与目标相等。

192² 上校准赢家为自由折叠，12 个留出网格平均像素误差为 4.68613324；六面锁点为 4.67681134，改善率 +0.198925%，95% 区间 [−3.52982%, +4.67377%]。表面均值相对变化 −0.22195%。96² 的改善率 +0.58139%，区间 [−2.21187%, +4.07745%]。结果符合协议的 10% 驳回条件。

**独立空间测量。** 直接读取归档 OBJ，实施另一种二维计算。每条子像素扫描线与投影三角形边求交，再取区间并集、四点至少两点覆盖、四邻域边界。两条轮廓互查最近像素使用 KD 树，无需原程序的重心 z-buffer、形态腐蚀、距离变换。原方法与独立结果在以下四个输入完全相同，包含孔洞、细管和半分辨率案例。

| 网格/方法 | 视点 | 边长 | 两组轮廓像素数 | 双向合并 p95 像素 |
|---|---:|---:|---:|---:|
| ridge-3 / silhouette | 20 | 96 | 325 / 322 | 2 |
| braid-1 / free | 9 | 192 | 1111 / 1131 | 5.3851648071 |
| flute-3 / silhouette | 11 | 192 | 401 / 394 | 3.6055512755 |
| pod-1 / curvature | 0 | 96 | 211 / 208 | 2 |

本独立核算抽查四个实际网格视点，全部 3,840 行用原流水线重新生成。表面指标属于每向 4,096 个点的固定种子估计，受测对象为这些合成网格和正交视图；未涵盖真实资产。该冻结提交的 README 尚未纳入，后续文档可另行复查。

<details><summary>独立核验脚本（在项目工作副本完成上述 rerun 后运行）</summary>

```python
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from zipfile import ZipFile
from io import StringIO
import csv,json,hashlib
expected=Path('evidence'); actual=Path('rerun')
for name in ('meshes.csv','views.csv','result.json','protocol.json'):
 b=(expected/name).read_bytes(); assert b==(actual/name).read_bytes()
 print(name,hashlib.sha256(b).hexdigest())
with ZipFile(actual/'geometry.zip') as a,ZipFile(expected/'geometry.zip') as b:
 assert set(a.namelist())==set(b.namelist())
 assert all(a.read(n)==b.read(n) for n in a.namelist())
 print('identical archive member bytes',len(a.namelist()))
views=list(csv.DictReader((actual/'views.csv').open()))
meshes=list(csv.DictReader((actual/'meshes.csv').open()))
assert all(float(r['identity'])==0 and r['target_faces']==r['actual_faces'] for r in meshes)
print('views, summary, identities',len(views),len(meshes),sum(float(r['identity'])==0 for r in meshes))
def obj(z,name):
 data=z.read(name).decode().splitlines()
 return np.array([l.split()[1:] for l in data if l.startswith('v ')],float),np.array([l.split()[1:] for l in data if l.startswith('f ')],int)-1
def mask(p,f,center,radius,cam,n):
 ref=np.eye(3)[1 if abs(cam[2])>=.9 else 2]
 right=np.cross(ref,cam);right/=np.linalg.norm(right);up=np.cross(cam,right)
 pts=((p-center)/radius)@np.array([right,-up]).T
 pts=(.5+.46*pts)*(2*n)
 occupied=np.zeros((2*n,2*n),np.uint8)
 for tri in pts[f]:
  for iy in range(max(0,int(np.ceil(min(tri[:,1])-.5))),min(2*n-1,int(np.floor(max(tri[:,1])-.5)))+1):
   y=iy+.5
   cuts=[]
   for u,v in zip(tri,np.roll(tri,-1,axis=0)):
    if min(u[1],v[1])<=y<max(u[1],v[1]):
     cuts.append(u[0]+(y-u[1])/(v[1]-u[1])*(v[0]-u[0]))
   if len(cuts)==2: occupied[iy,max(0,int(np.ceil(min(cuts)-.5))):min(2*n,int(np.floor(max(cuts)-.5))+1)]=1
 solid=(occupied[::2,::2]+occupied[::2,1::2]+occupied[1::2,::2]+occupied[1::2,1::2])>=2
 inside=solid.copy()
 for axis in (0,1):
  for shift in (-1,1): inside &= np.roll(solid,shift,axis=axis)
 return np.array(np.where(solid & ~inside)).T
def distance(a,b):
 return np.quantile(np.r_[cKDTree(a).query(b)[0],cKDTree(b).query(a)[0]],.95)
cams=np.array(json.loads((actual/'protocol.json').read_text())['cameras'])
with ZipFile(actual/'geometry.zip') as z:
 for mesh,method,view,size in [('ridge-3','silhouette',20,96),('braid-1','free',9,192),('flute-3','silhouette',11,192),('pod-1','curvature',0,96)]:
  p,f=obj(z,mesh+'/source.obj'); q,g=obj(z,mesh+'/'+method+'.obj')
  center=(p.min(0)+p.max(0))*.5; radius=np.linalg.norm(p-center,axis=1).max()
  a=mask(p,f,center,radius,cams[view],size);b=mask(q,g,center,radius,cams[view],size)
  val=distance(a,b)
  ref=next(float(row['p95_px']) for row in views if row['mesh']==mesh and row['method']==method and int(row['view'])==view and int(row['pixels'])==size)
  print(mesh,method,view,size,len(a),len(b),val,ref)
  assert abs(val-ref)<1e-9
```

</details>

## 最终独立复核 · 2026-12-01

复核提交 `efcdd596e4351cc03fce1030203e28e9b51252a7`，审查人 `/root/review_reproduction`，未参与实现。分别按 Git 树哈希核验、提取此提交四个项目共 144 个 blob，在干净的项目工作副本运行下述命令。运行目录应为对应项目根目录，输出目录须尚未存在。复核环境沿用本报告前列版本。

用同一独立单跑命令在 V1 与 V3 构造 braid-1，再与各自批量网格行核对。旧单例种子 20261201、free 组表面误差 0.00940773518；旧批量种子 20261202、误差 0.00939419435。修订后单例与批量均为后者，8 个网格行逐字段相同。新 README 说明了相反轴向的投影关系和深度投票差异。

```sh
export OPENBLAS_NUM_THREADS=1
python -B silhouette.py bench --out rerun
python -B silhouette.py compare --family braid --variant 1 --out rerun-single
python -B transfer.py --out rerun-transfer
python -B -m unittest -v
python -B reviews/reproduction_probe.py
```

14 项测试通过。重建的基准 ZIP 文件及相机迁移的全部五份输出（含 36 个 OBJ 的 ZIP）逐字节相同。由 864 个原始留出视点重新求平均，canonical、tilt31、tilt67 收益分别为 +0.198925%、−3.693690%、+0.514779%。直接取保存的顶点号集合求交并比，三组均值为 1、0.05、0。36 例翻转六次投票次序的负控均成立。

取固定世界坐标的原始 OBJ、旋转投票输出与自由折叠对照，以独立的扫描线三角形区间并集和轮廓 KD 树求 p95。在 flute-3、tilt31、第 21 个零基留出方向，旋转组和自由组为 7.61577311 与 3.60555128 像素；flute-2、tilt67、方向 0 则为 5.09901951 与 8.54400375。两组的变化方向相反，四个值与发布行相同。

**最终判定：通过。** 单例可复现性问题已修复，归档成员时间已固定。旋转分析限指定的三个训练坐标系、12 个网格和 24 个评估方向；多处抽查的独立扫描线验证针对轮廓，未单独验证一般网格的自交。
