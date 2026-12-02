# P03 方法与实现独立审查

审查任务 `/root/methods`，作者 `/root/p03`。检查冻结 V1 `030ebb8c6b3ad998444c30a5ae6b443a47b404a0`。按批次 proposals.json P03 与 protocol.md 验证几何采样、方向计数、求积真值、配对基线、预注册样本及最坏误差。已发布主实验通过，两个通用入口有修改项。

在冻结目录运行 `python3 -B -m unittest -v`，8 项通过。另运行 `python3 -B /tmp/review-60-methods-p03/oracle.py /workspace/review60/V1-P03/evidence/study`。下附审查脚本使用本机另装的 NumPy 和 SciPy，在宽裕外框独立生成布尔掩模，利用二维平移差直接数四向不相等邻对，用完全椭圆积分计算连续长度。全设计的 1,920 个姿态、全部前景像素数、四向交叉数、5,760 次估计均相符。最大非零真值误差只占所报求积截断界 2.23×10⁻⁸。每个注册形状与像距组合，三种方法均共享同一掩模与真值。两主椭圆四向法均值/最坏为 0.6242%/1.8359%、1.0824%/3.5755%，严格优于两基线；全表 462 个四向未严格改善的样本复现。

**P03-M01 · 待修。** 在冻结目录实跑 `python3 -B gauge.py measure rectangle --width 10 --height 4 --angle=-1e-15` 返回 1，geometry.py 的 rotation 查表抛出 IndexError。输入为有限角度；极小负值的浮点取余会舍入成 360.0，象限编号变为 4。建议归一后处理回绕端点，使用 CLI 回归负微角，并顺手检查二维微小负相位的归一化输出。

**P03-M02 · 待修。** 分析入口只验证设计文件的散列和总姿态数，缺少实际姿态与设计笛卡尔积的逐项一致性检查。实际替换 `('oval_4_1',1,0,0,0)` 组三种方法的 pitch，使其成为 1.125。运行 `python3 -B analyze.py /tmp/review-60-methods-p03/moved` 返回 0，仍声称 128 个主姿态和 H1 获支持，实际只有 127 个；四向均值从 1.0824% 变为 1.0793%。请在声明样本数和生成结论前拒绝任何缺失或新增的键。以上编辑只在临时副本中，随附数据的键集合已独立核对。复现副本可用以下命令生成。

```sh
mkdir -p /tmp/review-60-methods-p03/moved
cp evidence/study/design.json /tmp/review-60-methods-p03/moved/
sed 's/^oval_4_1,ellipse,32.0,8.0,1.0,0.0,0.0,0.0,/oval_4_1,ellipse,32.0,8.0,1.125,0.0,0.0,0.0,/' evidence/study/raw.csv > /tmp/review-60-methods-p03/moved/raw.csv
python3 -B analyze.py /tmp/review-60-methods-p03/moved
```

以下独立脚本保存为上列 `oracle.py` 可重放。

```python
import csv,itertools,json,math,sys
from collections import defaultdict
from pathlib import Path
import numpy as np
from scipy.special import ellipe

root=Path(sys.argv[1])
d=json.loads((root/'design.json').read_text())
groups=defaultdict(list)
with (root/'raw.csv').open() as f:
    for r in csv.DictReader(f):
        groups[(r['shape_id'],*(float(r[k]) for k in ('pitch','angle_deg','phase_x','phase_y')))].append(r)
shapes={s['id']:s for s in d['shapes']}
assert set(groups)==set(itertools.product(shapes,d['pitches'],d['angles_deg'],d['phases'],d['phases']))
worst_truth_ratio=0; reversal=0; datasets=defaultdict(list)
for (name,h,deg,px,py),rows in groups.items():
    s=shapes[name]; a,b=s['width']/2,s['height']/2
    m=math.ceil(math.hypot(a,b)/h)+3
    y,x=np.mgrid[-m:m+1,-m:m+1]; X=(x-px)*h; Y=(y-py)*h
    angle=math.radians(deg); u=X*math.cos(angle)+Y*math.sin(angle); v=-X*math.sin(angle)+Y*math.cos(angle)
    if s['kind']=='circle': mask=(X*X+Y*Y <= a*a*(1+4e-15)); truth=2*math.pi*a
    elif s['kind']=='rectangle': mask=(np.abs(u)<=a*(1+2e-15)) & (np.abs(v)<=b*(1+2e-15)); truth=4*(a+b)
    else: mask=(u/a)**2+(v/b)**2<=1+4e-15; truth=4*max(a,b)*ellipe(1-(min(a,b)/max(a,b))**2)
    counts=[np.count_nonzero(mask!=np.roll(mask,shift,axis=(0,1))) for shift in ((0,1),(1,0),(1,1),(1,-1))]
    expected=[h*sum(counts[:2]),math.pi*h*sum(counts[:2])/4,math.pi*h*(sum(counts[:2])+sum(counts[2:])/math.sqrt(2))/8]
    scored={}
    for r in rows:
        assert counts==[int(r[k]) for k in ('cross_h','cross_v','cross_dplus','cross_dminus')]
        assert int(r['pixels'])==mask.sum()
        bound=float(r['quad_bound']); err=abs(truth-float(r['truth']))
        if bound: worst_truth_ratio=max(worst_truth_ratio,err/bound)
        assert err<=bound+4*math.ulp(truth)
        i=('edges','crofton2','crofton4').index(r['method'])
        assert abs(float(r['estimate'])-expected[i])<1e-12
        scored[r['method']]=abs(expected[i]/truth-1)*100
        if h==1 and name in ('oval_2_1','oval_4_1'):
            datasets[name,r['method']].append(scored[r['method']])
    reversal+=int(scored['crofton4']>=scored['crofton2'])
print('verified poses',len(groups),'H2 counterexamples',reversal,'max truth error/truncation bound',worst_truth_ratio)
for k,vs in sorted(datasets.items()): print(k,len(vs),round(sum(vs)/len(vs),4),round(max(vs),4))
```

## V3 最终方法复验

评审 `/root/methods`，冻结 SHA `6140b4f0a9786efeeb64f2500e346594c2e57c34`。**通过；P03-M01、P03-M02 均已关闭。** 在冻结目录运行 `python3 -B -m unittest -v`，11 项通过。以 `python3 -B gauge.py measure rectangle --width 10 --height 4 --angle=-1e-15` 重试旧失败输入，成功测得 55 像素，四向交叉 (10,22,30,30)；再附 `--phase -0.000000000000000000001 0` 同结果。用 `python3 -B analyze.py /tmp/review-60-methods-p03/moved` 核查初评保留的 1.125 错位副本，退出 2，准确指出未登记的键。原上节 oracle.py 在 V3 的 `evidence/study` 重算通过全部 1,920 个姿态，仍有 462 个 H2 反例。

新 `--explain` 以有限法向的连续投影分离方向采样和格点采样的有符号贡献。在冻结目录运行 `python3 -B gauge.py measure ellipse --width 32 --height 8 --angle 45 --pitch 2 --explain`，最大逆转的二向贡献为 +6.7707% 与 −6.0601%，四向为 −0.8371% 与 −6.7271%。独立用连续边界顶点投影的最大值减最小值构造方向宽度，验证圆、两种颠倒长短轴的椭圆和矩形，在 7 个角度（含负角和越过整圈）共 84 个方向极限值。椭圆与圆各取 65,536 个周界点，最大相对差 8.20×10⁻¹⁰。运行下列脚本的命令为 `OPENBLAS_NUM_THREADS=1 python3 -B /tmp/review-60-methods-p03/final.py /workspace/review60/V3-P03`。

```python
import math,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,sys.argv[1])
from geometry import Shape
from diagnostics import directional_limits
t=np.arange(65536)*2*np.pi/65536
n=np.radians([0,90,45,135]); normals=np.stack([np.cos(n),np.sin(n)])
mx=0.0; count=0
for kind,w,h in [('circle',17,17),('ellipse',31,3),('ellipse',4,23),('rectangle',19,5)]:
    pts=(np.array([[-w/2,-h/2],[-w/2,h/2],[w/2,h/2],[w/2,-h/2]]) if kind=='rectangle' else np.stack([w*np.cos(t)/2,h*np.sin(t)/2],axis=1))
    for a in [-45.2,-1e-15,0,13,105.3,278,721]:
        c,s=math.cos(math.radians(a)),math.sin(math.radians(a))
        widths=np.ptp(pts@np.array([[c,s],[-s,c]])@normals,axis=0)
        truth=[2*sum(widths[:2]),np.pi/2*sum(widths[:2]),np.pi/4*sum(widths)]
        obs=directional_limits(Shape(kind,w,h),a)
        for f,v in zip(('edges','crofton2','crofton4'),truth):
            mx=max(mx,abs(v-obs[f])/obs[f]); count+=1
assert mx<2e-9
print('sampled boundary projection, outputs',count,'max relative delta',mx)
```
