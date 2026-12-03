# P04 独立复现与反例评审 C · 终审

共同冻结提交 `205a1328ba2c4fd500931e969853110ac04c05fa`，项目 tree `fbab6f8ab2a2b79791843182802ae237e9ed5aae`。逐项读取 V1 三份评审，再归档对应子树到独立临时目录。实际环境为 Linux 6.18.64 x86_64、Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8、mpmath 1.3.0，使用已安装依赖。

## 复现命令

```sh
project=tube-fall--b32bae--p04
scratch=$(mktemp -d)
git archive --prefix="$project/" 205a1328ba2c4fd500931e969853110ac04c05fa:"$project" | tar -xf - -C "$scratch"
cd "$scratch/$project"
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg
export MPLCONFIGDIR="$scratch/mpl" XDG_CACHE_HOME="$scratch/cache"
python -B v0.py > ../p04-v0.txt
python -B test_physics.py
python -B reproduce.py --out reproduced
python -B run.py row 0.028 --k 1.0625620417927177 --uk 0 --ur 0 > ../p04-point.json
python -B run.py measure examples/shared_ruler.json > ../p04-ruler.json
```

## 实际结果和判定

**通过。** 17 项自测通过。reproduced/ 的 9 个文件逐字节与冻结输出相同，V2 的原失败输入 CLI 输出亦逐字节相同。小比三行的 Stokes 与五次式中位绝对误差为 63.57310%、4.58903%，强限域全部五行的五次式误差超过 100%。查看 wall_effect.png 的速度比与黏度比两个面板及 shared_scale.png 中绘出的共享／独立公差；高比几何的独立公差线明显宽于共享线。两图 SHA-256 前 16 位为 `5905352c726522c9`、`27697e3e34388eb1`。

零宽输入 λ=0.028、k=1.0625620417927177 返回两项包含判断均真，输出范围 [1,1]。上下相邻可表示 k 均得到两项假。旧同尺 ±1% 例经 CLI 复算可得黏度 [1.08970514,1.11171939] Pa·s，单项边界相同的独立输入盒为 [1.06812682,1.13417837]。独立压力条件改用 2.5% 同尺误差并另给球径 ±0.3 mm 私有误差，从物理公式直接代入端点得 [0.8329914482742764,1.384058247154868] Pa·s，与程序在 10⁻¹⁴ 内相符。该自选小比区间内 d²F(d/D) 单调，端点足以确定真实极值。所有半宽归零后，返回上下界均与名义值逐位相等。

独立从冻结的 12 行出版表转录计算三种分组，五次式小／中／强三组中位绝对误差依次为 (4.5890,51.1641,335.5046)%、(4.3989,50.7426,334.7056)%、(3.6319,21.4755,334.7056)%。最后一种组数为 2/5/5，几何舍入改变中间组幅度。此处验证转录表的处理，源论文的逐次观测、三长度共同误差的实际大小及端部轨迹仍然未知；区间为确定性输入模型的界。

## 独立计算与对照输入

在上述临时项目目录继续运行，使用前面命令生成的数据。

```sh
PYTHONPATH=. python - <<'PY'
from pathlib import Path
from itertools import product
from math import nextafter,inf
import json,subprocess,statistics,csv
def row(r,k):
 return json.loads(subprocess.check_output(['python','-B','run.py','row',str(r),'--k',str(k),'--uk','0','--ur','0']))
k=1.0625620417927177
for raw in [nextafter(k,-inf),k,nextafter(k,inf)]:
 v=row(.028,raw);print('point',raw,*[v[f] for f in ['faxen_in_k_interval','faxen_box_contains_one','faxen_ratio_box_lo','faxen_ratio_box_hi']]);assert v['faxen_in_k_interval']==v['faxen_box_contains_one']==(raw==k)
c=json.load(open('examples/shared_ruler.json')); mu=json.load(open('../p04-ruler.json'))['faxen_Pa_s']
for v,rate,private in [('zero',0.,0.),('shared',.025,0.),('both',.025,.3)]:
 c['halfwidths']['d_mm']=private;c['common_length_scale_halfwidth']=rate
 p=Path('../p04-own.json');p.write_text(json.dumps(c));z=json.loads(subprocess.check_output(['python','-B','run.py','measure',p]));bound=z['input_box_bounds']['faxen_Pa_s']
 def derived(d,D,L):
  x=d/D; f=1-2.10444*x+2.08877*x**3-.94813*x**5
  return (2400-1250)*9.80665*(d*1e-3)**2*20/(18*L*1e-3)*f
 oracle=[derived((2+delta)*(1+s),12*(1+s),30*(1+s)) for s,delta in product([-rate,rate],[-private,private])]
 print(v,'bound',bound,'oracle',min(oracle),max(oracle));assert abs(bound[0]-min(oracle))<1e-14 and abs(bound[1]-max(oracle))<1e-14
 if v=='zero':assert bound==[mu,mu]
src=list(csv.DictReader(open('data/phetmatsri_2013.csv')))
for case in range(3):
 groups={'small':[],'middle':[],'strong':[]}
 for row in src:
  r=float(row['lambda']);d=float(row['d_mm'])/float(row['D_mm']);k=float(row['k']);g=r if case<2 else d;x=r if case==0 else d
  groups['small' if g<=.31 else ('strong' if g>=.80 else 'middle')].append(abs(100*((1-2.10444*x+2.08877*x**3-.94813*x**5)*k-1)))
 print('independent regroup',case,[(len(v),statistics.median(v)) for v in groups.values()])
PY
```
