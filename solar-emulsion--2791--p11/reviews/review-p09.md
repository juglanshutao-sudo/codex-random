# P11 冻结 V1 独立复核 · 曝光账本与投影采样

评审 /root/p09，未参与 P11 实现。2026-12-01，先封存四幅正负片的盲观，再将指定快照复制到 /tmp/2791-p09-review/p11 独立运行。快照 4799da4cd87232e06acdb101a0a117a74c53a00e，项目树 16e357bca84a898ab2d24fa60326b687d5ce1131。Linux 6.18.64 x86_64、Python 3.12.14、NumPy 2.3.5、Pillow 13.0.0。

## 文献、假设与艺术呈现

实际打开并核对以下原文。NOAA 年相位、时间方程、赤纬和高度近似与代码中的系数一致。使用当地平太阳时后，经度只需进入轨道相位的 UTC 换算；以几何日心高度大于零统计的是几何日照，和 NOAA 给视圆盘与折射使用的 90.833° 日出判据有明确差别。艺术样片将地貌、纸色、云量与曝光相区分，README 已明示虚构场景。[NOAA 方程](https://gml.noaa.gov/grad/solcalc/solareqns.PDF)

ESO 记录了针孔纸面长时扫描、数字反相、云隙和反射，NASA 的布里斯托桥作品提供有前景参照的跨季曲线。P11 可在虚构港吊的背后遮断线条，并把正片和负片做成逐通道严格互补，这两点与选取的展示方式吻合。现有净图适合展陈。若深化季节辨读，建议另制带坐标、朝向和三个代表日期的接触印样；保留无标记原片。[ESO](https://www.eso.org/public/images/lasilla_solargraph-cc/) · [NASA APOD](https://science.nasa.gov/image-article/apod-2009-january-15-suspension-bridge-solargraph/)

## 实现与复现

在项目副本根执行 `python -B -m unittest discover -s tests -v` 和 `python -B verify.py`，两者退出 0。六项回归通过。verify 实际从每组配方重跑公开 CLI，然后比较每个发货文件的字节、重新解码图片检查反相，并将 NPZ 中的线性曝光与 CSV 汇总对照。

| 重建样本 | 尺寸 / 天数 | 有效分钟 | 有直接曝光的像素 | 结果 |
|---|---:|---:|---:|---|
| 01-dry-dock | 1200×768 / 104 | 35123.031 | 214788 | 五个文件逐字节重建，反相和遮挡检查通过 |
| 02-midnight | 720×461 / 36 | 26476.605 | 22826 | 同上 |
| 03-dark-control | 320×205 / 3 | 0.000 | 0 | 同上 |

独立额外边界以 clear、flat、360° 视场、90° 上沿各取一日。北极 2024-06-21、南极 2024-12-21 的 daylight/camera/effective 均约 1440 分钟，季节反转全部为零。日期 0001-01-01、2024-02-29、9999-12-31 在东西经 180°、本地日两端的坐标全有限。CLI 以 `--start 9999-12-31 --days 2` 或 `--fov inf` 退出 2，未建目标目录；合法左右端点、最大种子与 360° 朝向可正常显影。

## 反例一 · 近天顶晴空仍有大量采样空洞

最小复现使用一个晴日和普通合法相机参数。运行 `python emulsion.py --lat .8 --lon 0 --start 2025-03-21 --days 1 --facing 180 --fov 300 --top 90 --width 1200 --scene flat --weather clear --seed 71 --output zenith`。取原始曝光顶端 37 行，对照同一模型仅改变采样步长；每像素超过 1e-10 分钟计入覆盖。

| 步长 | 峰值高度 | 顶部覆盖像素数 | 其中冻结版为零的像素 | 全图分钟 |
|---|---:|---:|---:|---:|
| 20 秒 | 89.1362° | 408 | 0 | 719.666667 |
| 2 秒 | 89.1362° | 1358 | 957 | 719.833333 |
| 0.5 秒 | 89.1362° | 1390 | 983 | 719.841667 |

该反例峰值未触及 90° 奇点；观测到的空洞可以由缩小时间步填补。原版已提示近天顶稀疏，但总曝光守恒仅能检验账本，无法保障晴空轨迹的连续阅读。建议 V2 针对高投影速度细分，再用独立高密采样对照覆盖率和总分钟，同时检查不会跨画幅拼接缝、遮挡或云隙产生错误连线。

## 反例二 · 午夜山脊的统一位置断口

盲审先指出第二组图片正中低谷出现多条短折痕。核对这张真实配方的 35 个相邻日界，在午夜前后各 10 秒取样。时间相隔 20 秒，投影在 x=358.54–361.49，几何位移最大仅 0.1761 像素；19 处云层透过率变化超过 0.25，其中 11 处超过 0.75，最大一次由 0 跳至 1 或反向。源码中每个公历日期独立生成 veil 与两组插值控制点，日内连续、相邻日界没有共享控制点。许多日期边界投到同一近午夜位置，因此形成系统性风险。此证据能定位不连续机制，无法将每条细线上的所有亮度变化都归因于它。

建议在保持给定日期可单独复现的前提下，让连续历时上的天气过程跨午夜衔接。复验应覆盖相邻日的一侧极限、截短日期范围后的重叠结果、天气极值和保能量。此处应修天气，不宜对最终图像统一抹平。

### 最小复算片段

保存为项目根目录的临时 review.py，运行 `python -B review.py`。不会修改样片。

```python
from datetime import date,timedelta
from types import SimpleNamespace as NS
import numpy as np
import emulsion as e
day=date(2025,3,21)
a=NS(lat=.8,lon=0,facing=180,fov=300,top=90,seed=71,weather='clear')
mask=e.landscape(1200,768,90,'flat')
for seconds in (20,2,.5):
    e.STEP=seconds/60
    raw,_=e.collect(a,day,1,mask)
    hit=raw[:37]>1e-10
    if seconds==20: base=hit.copy()
    print(seconds,hit.sum(),(hit&~base).sum(),raw.sum())
changes=[];centres=[];lengths=[]
for n in range(35):
    d=date(2025,5,20)+timedelta(days=n)
    pts=[]
    for dt,t in [(d,1440-1/6),(d+timedelta(days=1),1/6)]:
        m=np.array([t])
        az,al=e.sun(dt,m,69.65,18.96)
        x,y,_=e.project(az,al,0,320,720,461,46)
        pts.append((x[0],y[0],e.transmission(dt,192,m,'seeded')[0]))
    p,q=pts
    changes.append(abs(q[2]-p[2]))
    centres.append((p[0]+q[0])/2)
    lengths.append(np.hypot(p[0]-q[0],p[1]-q[1]))
print(sum(x>.25 for x in changes),sum(x>.75 for x in changes),max(changes),
      min(centres),max(centres),max(lengths))
```

**结论。** 已发布三组样片、配方、曝光表、掩膜和负片可复现，极区与合法参数边界通过。需改善高投影速度下的离散空洞，以及云层在极昼午夜附近的日界突跳。两项修正之后保留独立复验；相机未标定为物理观测设备。
