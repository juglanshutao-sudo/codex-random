# P02 方法与实现评审 · 移动点格的面积误差

批次 20261202-88ba674b，模式 create_batch，独立方法与实现评审 /root/methods，回报 /root。审查提交 `3a23ee383656b5a26dfe105e35e30f78c0570f1e`。在仓库根执行 `git diff --exit-code 3a23ee3 -- *88ba674b--p0[1-4]` 返回 0，复制四个项目到独立临时目录复验。以下命令均在对应项目副本目录运行。

**判定：达标。四个薄条对照的解析方差比均落在预定模拟区间。**

## 研究问题与核验

在每种相同真面积、同一 m² 次包含判定预算下，代码生成共享二维偏移、逐格独立二维偏移和全框独立点。检查了各条件和方法的 PCG64 子流，随机平移以格宽为单位。矩形包含条件在局部坐标左闭右开；0° 和 30° 薄条都完全落在单位框内。每次 m 相同的两种方向间可以比较，跨 m 的薄条高度随 m 改变，README 已标明。

独立读取 `hits.csv.gz` 的 24576 行（73728 个整数），以 Python statistics 分别计算 18 组的方差比、RMSE、零命中、32 个批组的对数方差比区间，全部与 CSV 一致（相对误差低于 10⁻¹²）。另从平移矩形与自身的解析重叠面积复核主要结论。对每个格差 (i/m,j/m) 旋回矩形局部坐标 (u,v)，重叠面积为 max(0,w−|u|) max(0,h−|v|)。含零格差的合计除以 m² 再减真面积平方，得到估计量的方差。IID 理论方差为 A(1−A)/m²。两者之比和实测比按同条件比较。

| m | 角度 | 理论比 | 实测比 | 发布的近似 95% 区间 |
|---:|---:|---:|---:|---:|
| 16 | 0° | 6.0472441 | 6.0473333 | 5.708–6.407 |
| 16 | 30° | 0.0785083 | 0.0807454 | 0.074–0.089 |
| 32 | 0° | 12.0470588 | 12.0755323 | 11.277–12.931 |
| 32 | 30° | 0.0759596 | 0.0773813 | 0.072–0.083 |

`python -B run.py measure --grid 2 --rect 0.5 0.125 --angle 0 --repeats 16 --seed 29 --out /tmp/methods-88ba/perimeter` 与 `python -B run.py report /tmp/methods-88ba/perimeter` 输出相同。三组零命中分别为 16/16、10/16、12/16；IID 样本方差为零时报告 n/a。`python -B run.py measure --grid 2 --rect 1 1 --angle 45 --repeats 2 --out /tmp/methods-88ba/too-wide` 返回 2，提示旋转图形越界。

## 提升与边界

可把上述矩形重叠公式和四个理论比加入验证程序或结果图，在 30° 条件也有无需蒙特卡洛的对照。验收时应在 0° 退化到已知二点分布，30° 两个 m 分别得到上表数值。未评估真实点格偏移、手工测量成本及其他方向，报告也将主结论限于预先指定的形状和角度。

## 独立探针复现命令

在本项目目录执行下列命令。脚本的实际运行方式为 `PYTHONPATH=. python -B /tmp/methods-88ba/m2.py`，此处内联相同内容，便于换机器运行。

```sh
PYTHONPATH=. python -B - <<'PY'
from pathlib import Path
from collections import defaultdict
import csv,gzip,json,math,statistics as s
folder=Path('evidence/study')
manifest=json.loads((folder/'manifest.json').read_text())
groups=defaultdict(list)
with gzip.open(folder/'hits.csv.gz','rt') as f:
    for i,r in enumerate(csv.DictReader(f)):
        case,trial=divmod(i,4096)
        assert case==int(r['case']) and trial==int(r['trial'])
        for method in ('iid','stratified','lattice'):
            groups[case,method].append(int(r[method]))
rows=list(csv.DictReader((folder/'summary.csv').open()))
for r in rows:
    c,method=int(r['case']),r['method']
    dims=manifest['cases'][c]
    m=dims['m']
    expected=dims['width']*dims['height'] if dims['shape']=='rect' else math.pi*(dims['width']/2)**2
    h=groups[c,method]
    x=[k/m**2 for k in h]
    ref=groups[c,'iid']
    ratio=s.variance(h)/s.variance(ref)
    rmse=math.sqrt(s.mean((z-expected)**2 for z in x))
    assert math.isclose(ratio,float(r['ratio']),rel_tol=1e-12) and math.isclose(rmse,float(r['rmse']),rel_tol=1e-12)
    assert h.count(0)==int(r['zero_count']) and int(r['repeats'])==len(h)==4096
    logs=[math.log(s.variance(h[j:j+128])/s.variance(ref[j:j+128])) for j in range(0,4096,128)]
    for sign,key in [(-1,'lower95'),(1,'upper95')]:
        assert math.isclose(float(r[key]),ratio*math.exp(sign*1.96*s.stdev(logs)/math.sqrt(32)),rel_tol=1e-12)
    if dims['shape']=='rect' and method=='lattice':
        # Translate a rectangle into its own local axes before multiplying overlaps.
        a=math.radians(dims['angle'])
        w,hgt=dims['width'],dims['height']
        overlaps=[]
        for ix in range(-m,m+1):
            for iy in range(-m,m+1):
                u=(ix*math.cos(a)+iy*math.sin(a))/m
                v=(-ix*math.sin(a)+iy*math.cos(a))/m
                overlaps.append(max(0,w-abs(u))*max(0,hgt-abs(v)))
        var=math.fsum(overlaps)/m**2-expected**2
        theory=var/(expected*(1-expected)/m**2)
        print('m angle exact_ratio measured_ratio',m,dims['angle'],round(theory,7),round(ratio,7))
        assert float(r['lower95'])<theory<float(r['upper95'])
print('raw',sum(map(len,groups.values())),'summaries',len(rows))
PY
```


## 最终源码 6f0d666 · 方法签核达标

最终源码提交 `6f0d6667a3fde51f58cd6a53553155b63ec7a6de`，项目树 `c1aa67fb0f568e8184da04230e9ec2683c6c1e78`。相对初审的六个变更文件为 README、绘图程序和图像、新增 orientation.py 及两份方向扫描 CSV。原模拟器及归档计数均相同。对 `65ba885c` 比较该项目只新增 project.json。

独立验算用凸多边形裁剪，把平移后的四边形逐边裁进原矩形，再用鞋带公式计算交面积。程序遍历旋转外接圆距离范围中的所有格差。182 行中，m=16、32 的方差比与 CSV 的最大绝对差分别为 1.25×10⁻¹⁴ 和 3.75×10⁻¹⁴。分别运行 `python -B orientation.py --grid 16 --rect .5 .015625` 与 `python -B orientation.py --grid 32 --rect .5 .0078125`，输出与两份 CSV 用 cmp 逐字节比较相同。

45° 时高度 h=1/(4m)。错开对角线一档的法向距离为 1/(√2 m)>h，交面积严格为零。沿对角线只有 J=⌊wm/√2⌋ 档非零；正负位移的交面积合计为 A+2h[Jw−√2J(J+1)/(2m)]，其中 A=wh 含零位移。该合计除以 m² 再减 A² 得平移方差。60 位十进制复算的方差比分别为 **3.7258070083536565** 和 **7.3614939461491105**。同预算 30° 时为 **0.07850828132476713** 和 **0.07595956889764933**。两种格距的 45° 反例都支持结论，预先注册的两种方向与扩展后的逐度扫描在 README 中有清楚说明。

另运行 `python -B run.py study --repeats 2 --seed 3 --out /tmp/methods-final-88ba/short`，接着运行 `python -B figure.py /tmp/methods-final-88ba/short /tmp/methods-final-88ba/short.svg`。SVG 包含真实重复数 2 和四项 undefined。复验范围为预设薄条、两个格距的全部整数角度、短实验的缺失方差比展示。

从对应项目目录执行的独立探针如下。

```sh
PYTHONPATH=. python -B - <<'PY'
import csv, math
from pathlib import Path
from decimal import Decimal as D,getcontext
getcontext().prec=60

def cross(a,b):
    return a[0]*b[1]-a[1]*b[0]

def minus(a,b):
    return (a[0]-b[0],a[1]-b[1])

def area_intersection(poly,dx,dy):
    inside=[(x+dx,y+dy) for x,y in poly]
    for i,corner in enumerate(poly):
        edge=minus(poly[(i+1)%4],corner)
        if not inside: return 0
        updated=[]
        last=inside[-1];sl=cross(edge,minus(last,corner))
        for point in inside:
            sp=cross(edge,minus(point,corner))
            if (sl<0)!=(sp<0):
                frac=sl/(sl-sp)
                updated.append((last[0]+frac*(point[0]-last[0]),last[1]+frac*(point[1]-last[1])))
            if sp>=0: updated.append(point)
            last,sl=point,sp
        inside=updated
    return 0.5*math.fsum(cross(inside[j-1],p) for j,p in enumerate(inside))

for m in (16,32):
    rows=list(csv.DictReader(open(f'evidence/orientation-{m}.csv')))
    assert [float(r['angle_deg']) for r in rows]==list(range(91))
    w,h=.5,1/(4*m)
    highest=0
    for row in rows:
        a=math.radians(float(row['angle_deg'])); c,s=math.cos(a),math.sin(a)
        poly=[(x*c-y*s,y*c+x*s) for x,y in [(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]]
        extent=math.ceil(m*math.hypot(w,h))
        val=math.fsum(area_intersection(poly,i/m,j/m) for i in range(-extent,extent+1)
                      for j in range(-extent,extent+1) if i*i+j*j <= extent*extent)
        var=val/m**2-(w*h)**2
        iid=w*h*(1-w*h)/m**2
        ratio=var/iid
        highest=max(highest,abs(ratio-float(row['ratio'])))
        assert abs(var-float(row['shift_variance']))<1e-15 and abs(ratio-float(row['ratio']))<1e-12
    # In the 45-degree geometry only i=j differences can overlap.
    rt=D(2).sqrt();M=D(m);W=D(1)/2;H=1/(4*M);J=int(W*M/rt);A=W*H
    rr=(((A+2*H*(J*W-rt*J*(J+1)/(2*M)))/M**2)-A**2)/(A*(1-A)/M**2)
    assert abs(D(rows[45]['ratio'])-rr)<D('5e-14')
    print(m,'rows',len(rows),'max abs',highest,'45 exact',float(rr),'30 ratio',rows[30]['ratio'])
PY
```
