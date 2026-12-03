# P16 · 探索假设、既有工作与相位实验独立终审

评审人 /root/literature，未参与项目实现。2026-12-03 核读并复验冻结提交 `5da6faf8b3127661e28d5fc92f837b474fd24d4d`，项目树 `4c4a5cf8ac1aa81256258afc970cabc27627f9be`。**结论：研究问题和限定于 64 个相位的结果通过。** 下文另给出两个网格间反例，具体展示该范围的意义。

## 原始参照与研究增量

- 实际查看 msdfgen 作者仓库的命令说明。它提供单通道 sdf、多通道 msdf、指定距离范围与平移参数。本研究增量是让孔心、整孔窗和尖端分别有可追踪的世界坐标测量。没有进行两种程序的速度或精度对跑。[msdfgen](https://github.com/Chlumsky/msdfgen)
- 实际查看 Loop 与 Blinn §25.2、图 25-1 及隐式判别。原文以二次曲线与有向轮廓判定覆盖。项目保留可独立枚举的矢量基线，比较阈值重建所丢失的几何特征。[GPU Gems 3，第 25 章](https://developer.nvidia.com/gpugems/gpugems3/part-iv-image-effects/chapter-25-rendering-vector-art-gpu)
- 实际查看 Abbas、Doran、Evans 与 Lopez Mendez (2016) 的摘要、Overview 和图 1，文中从矢量线段与二次曲线直接计算距离并使用规范二次空间。项目通过驻点和端点求距，以独立折线逼近作为误差对照。[SIGGRAPH 2016 原文](https://history.siggraph.org/wp-content/uploads/2022/09/2016-Talks-Abbas_Practical-Analytic-2D-Signed-Distance-Field-Generation.pdf)
- 作为额外的直接原始参照，Green (2007) 采用单通道量化距离和双线性硬件过滤；§4.3 讨论这种表示会圆化角点。当前工作的贡献是同一素材在给定分辨率、带宽、相位及观察窗上的可复验误差量，不推断单通道算法的一般优势。[Valve 论文](https://cdn.akamai.steamstatic.com/apps/valve/2007/SIGGRAPH2007_AlphaTestedMagnification.pdf)

## 假设与结果

1. V0/V1 预案明确 1e−9 解析点阈值、160 个定种子探针的折线误差基线、12 种分辨率和带宽配置，以及同一孔心应存在开和闭两种状态。实际重跑的 6 个解析点误差均为零，160 点最大距离差 0.00003344754，低于本例折线界 0.00005089441。12 组覆盖了预期的开闭两种结局。
2. V3 明定 24×24 纹理、双侧半范围 6、视口边长 104、每轴八相位、固定中心 (74,16)、5×5 窗和尖端 (53,96)。原先 V1 独审已提出独立改变采样相位。V3 详细预案和原始数据首次同时进入本次冻结提交。Git 能证明早先的方法建议，精确方案写入与数据生成的先后仍依赖作者记录。
3. 12 组自动测试通过。主实验、相位表、汇总与三个相位的保存资产全部重建，两个 evidence 目录及两个 demo/phases 目录经 diff 逐字节一致。另从原始 JSON 用 1,024 段 Bernstein 弦独立逼近每条曲线，按折线投影、奇偶穿越和有理数双线性插值重算。64 行的孔心距离、窗口最小距离、尖端退缩均与冻结 CSV 相差小于 1e−10。因双线性函数在轴对齐子单元的最小值取于角点，纳入窗口裁切顶点可判整个窗是否封闭。尖端高度从各竖边的最高零交点取得。
4. 13/64 个相位下孔心在负区，24/64 个相位的孔窗无负区，另 27/64 个孔心已填而窗仍有负区。8×8 格点上的最小和最大尖端退缩分别为 0.4512195122 和 3.8694444444。额外评审在分母 16 的交错相位上测得 (3/16,14/16) 的 0.0181159420 和 (8/16,7/16) 的 3.8875000000。二者均超出原区间。README 已将极值限于 64 个预设相位，所以此项独立检验支持其边界表述。

本报告的窗内负区指标描述局部符号，原点相位质心与面积属于 512² 掩模估计。上述离散计数没有覆盖连续相位、其他字形、交叠轮廓、MSDF 或实际 GPU 采样器。有限探针的数值吻合也不替代全部浮点输入的正确性证明。

## 原命令

从冻结 Git blob 提取独立工作副本到 `/tmp/lit-b2cf-p16` 后，在该目录执行。Python 3.12.14、NumPy 2.3.5、Pillow 13.0.0。

```sh
mkdir -p /tmp/lit-b2cf-p16-v3-copy
cp -r . /tmp/lit-b2cf-p16-v3-copy
python -B -m unittest -q
python -B evidence/v0_trial.py
python -B experiment.py
python -B phase.py >/tmp/lit-b2cf-p16-run.json
diff -qr evidence /tmp/lit-b2cf-p16-v3-copy/evidence
diff -qr demo/phases /tmp/lit-b2cf-p16-v3-copy/demo/phases
```

以下独立复算仅读取原始轮廓与相位 CSV。没有调用项目的曲线求距、采样、插值或相位测量代码。

```sh
python -B - <<'PY'
import json, csv, math
from fractions import Fraction as F
from pathlib import Path
from functools import lru_cache
import numpy as np

# Independent polygon projection and odd/even test of original Keel vertices.
segments=[]
for ring in json.load(open('examples/keel.json'))['contours']:
    cur=start=complex(*ring[0][1:])
    for cmd in ring[1:]:
        if cmd[0]=='Q':
            c,e=complex(*cmd[1:3]),complex(*cmd[3:])
            t=np.arange(1,1025)/1024
            pts=(1-t)**2*cur+2*t*(1-t)*c+t*t*e
        else:
            pts=[complex(*cmd[1:]) if cmd[0]=='L' else start]
        for end in pts:
            if end!=cur: segments.append((cur,end))
            cur=end
a,b=np.asarray(segments).T
v=b-a
norm=(v.real**2+v.imag**2)
@lru_cache(None)
def tex(x,y):
    z=complex(float(x),float(y))
    t=np.clip(((z-a)*v.conj()).real/norm,0,1)
    dist=float(np.abs(z-a-t*v).min())
    cross=(a.imag>z.imag)!=(b.imag>z.imag)
    xs=a.real[cross]+(z.imag-a.imag[cross])*v.real[cross]/v.imag[cross]
    inside=np.count_nonzero(xs>z.real)%2
    d=dist if inside else -dist
    return math.floor(255*min(1,max(0,.5+d/12))+.5)
def run(ix,iy,den):
    h=F(13,3)
    cx=-2+(F(ix,den)+F(1,2))*h
    cy=-1+(F(iy,den)+F(1,2))*h
    def val(x,y):
        u=(x-cx)/h; w=(y-cy)/h
        i=math.floor(u); j=math.floor(w)
        v0=u-i; v1=w-j
        return sum((v0 if k else 1-v0)*(v1 if l else 1-v1)*
                   (F(tex(cx+h*(i+k),cy+h*(j+l)))-F(255,2))
                   for k in (0,1) for l in (0,1))
    def knots(low,high,origin):
        return sorted({low,high,*[origin+h*m for m in range(24) if low<origin+h*m<high]})
    X=knots(F(143,2),F(153,2),cx); Y=knots(F(27,2),F(37,2),cy)
    center=val(F(74),F(16))*12/255
    wmin=min(val(x,y) for x in X for y in Y)*12/255
    X=knots(F(45),F(59),cx); Y=knots(F(65),F(102),cy)
    ys=[]
    for x in X:
        heights=[val(x,y) for y in Y]
        for y1,y2,t1,t2 in zip(Y,Y[1:],heights,heights[1:]):
            if t1>=0>t2: ys.append(y1+(y2-y1)*t1/(t1-t2))
    return float(center),float(wmin),float(96-max(ys))
rows=list(csv.DictReader(open('evidence/phase-sweep.csv')))
allvals=[]
for r in rows:
    x,y=int(r['ix']),int(r['iy'])
    vals=run(x,y,8)
    err=max(abs(val-float(r[k])) for k,val in zip(('center_decode','window_min','tip_retreat'),vals))
    assert err<1e-10,(x,y,err)
    allvals.append(vals)
print('64 phase rows matched',sum(c<0 for c,w,t in allvals),sum(w>=0 for c,w,t in allvals),min(t for c,w,t in allvals),max(t for c,w,t in allvals))
new=[]
for x in range(16):
    for y in range(16):
        if x%2 or y%2:
            c,w,t=run(x,y,16)
            new.append((t,x,y))
print('192 interstitial phases; tip extrema', min(new),max(new))
PY
```
