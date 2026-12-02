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
