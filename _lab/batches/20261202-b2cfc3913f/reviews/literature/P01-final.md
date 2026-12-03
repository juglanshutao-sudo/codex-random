# P01 · 最终问题与既有工作复验

独立评审 /root/literature，2026-12-03。冻结提交 `3a6dd83d337805d1ad8734632852b12f24bc6387`，项目树 `14f062cd3ffb10c1e10e90d985a12012c81070cc`。从该提交按 Git blob 提取文件，工作目录为 `/tmp/lit-b2cf-final/bragg-breadth--b2cf--p01`。本评审未修改项目实现。

**结论：通过。** V2 消除了浮点舍入被解释为精度改善的情形。无噪声实例得到 `at_numerical_floor`。大噪声反例有四个非正样品观测，三种方法都正确记录状态。15 组测试通过，默认 81,000 行试次及全部既有文件逐字节重建。主试验 ε=400 µε 的零偏移条件支持预设的双误差改善，+0.45、+1.50 mrad 均未达预设标准。

V1 的机理差距得到解决。用中心化协方差从六个角独立回归 cosθ 对 sinθ，12 个临界两侧探针的预测截距与实测截距之差均小于 10⁻¹⁶ rad。20° 与 100° 跨度的无噪声临界标样偏移分别为 1.422713271 和 1.496884237 mrad。按试次 ID 重算全部九个共同有效子集并单独计算成对差的中位数。ε=400 µε、+1.50 mrad 下两种设计共同有效 208/500 次，宽减窄的尺寸、应变绝对误差之差中位数分别为 +782.515 nm、+108.685 µε。该正号与全体有效估计比较方向一致。[Williamson–Hall 原文图 3](https://www.xray.cz/xray/csca/kol2011/kurs/dalsi-cteni/clanky/Williamson-ActaMet-1953-1-22-WH-Plot.pdf)

**剩余限制。** 交集分析与数值地板属于修订后诊断。交集选择了两方案均可估的试次。临界点是共同恒定偏移、固定六峰、理想 Cauchy 模型下未截断 OLS 截距的零点，未经过实测光谱验证。预注册细门槛先于实验的精确时间仍无法通过 V1 Git 独立核实。

## 原命令与复算

以下命令在冻结项目目录执行。保留绝对临时路径以便重放，若更换目录，应同时替换 Python 中的路径。

```sh
python -B -m unittest -q
python -B verify_edges.py > /tmp/lit-b2cf-final/edges.json
cmp /tmp/lit-b2cf-final/edges.json evidence/edges-v2.json
python -B experiment.py study --out /tmp/lit-b2cf-final/bragg
diff -qr evidence/study /tmp/lit-b2cf-final/bragg
python -B diagnose.py --study /tmp/lit-b2cf-final/bragg --out /tmp/lit-b2cf-final/diagnosis
diff -qr evidence/diagnosis /tmp/lit-b2cf-final/diagnosis
```

独立复算使用以下原命令，全部断言通过。

```sh
python -B - <<'PY'
import csv, gzip, math
from fractions import Fraction
from statistics import mean, median
from pathlib import Path
root = Path('/tmp/lit-b2cf-final')
crit = list(csv.DictReader(open(root/'diagnosis/critical-offsets.csv')))
for row in crit:
    span = float(row['span_deg'])
    theta = [math.radians((70 + span*(i/5-.5))/2) for i in range(6)]
    x, y = list(map(math.sin,theta)), list(map(math.cos,theta))
    slope = sum((a-mean(x))*(b-mean(y)) for a,b in zip(x,y))/sum((a-mean(x))**2 for a in x)
    c0 = mean(y)-slope*mean(x)
    assert abs(1000*.9*.15406/80/c0 - float(row['critical_mrad'])) < 1e-12
    expect = .9*.15406/80 - float(row['bias_mrad'])*c0/1000
    assert abs(expect-float(row['measured_intercept_rad'])) < 1e-16
    assert row['status'] == ('ok' if expect>0 else 'nonpositive_intercept')
data = list(csv.DictReader(gzip.open(root/'bragg/trials.csv.gz','rt')))
for r in csv.DictReader(open(root/'diagnosis/common-valid.csv')):
    group = [p for p in data if p['method']=='corrected' and p['strain_ue']==r['strain_ue'] and p['bias_mrad']==r['bias_mrad']]
    sets = [{p['trial']:p for p in group if p['span_deg']==s and p['reason']=='ok'} for s in ['20','100']]
    ids = sets[0].keys() & sets[1].keys()
    assert len(ids)==int(r['common_valid'])
    for j, name in enumerate(['narrow','wide']):
        for field, target in [('size_abs_nm','d_med_nm'),('strain_abs_ue','e_med_ue')]:
            assert median(float(sets[j][i][field]) for i in ids)==float(r['common_'+name+'_'+target])
    for metric, col in [('size_abs_nm','d_med_nm'),('strain_abs_ue','e_med_ue')]:
        assert median(float(sets[1][i][metric])-float(sets[0][i][metric]) for i in ids)==float(r['paired_delta_'+col])
print('12 critical probes and all nine intersections matched')
PY
```

## fcc68362 复验补充 · 极窄角窗

独立检查提交 `fcc6836229954c3f30a2b0da49036cf6a241fb04`、项目树 `57f04c732dd542720756d9866202a41b19ae333a`。16 组测试通过，默认实验重建文件经 `diff -qr evidence/study /tmp/lit-b2cf-p01-narrow-default` 逐字节相同。先前严格零噪、零标样偏差的反例已修复。在 400 µε、三次试验下，20° 得到数值地板，1e−6°、1e−8°、1e−12° 得到 `numerical_conditioning_only`，1e−20° 的相同浮点角无法拟合，得到 `no_valid_pair`。

**该版本对极弱正噪声的判断仍有缺口。** 同一试验仅将样品噪声从 0 改为 1e−20 mrad，三种极窄角窗的判断均变为 `supported`，但每个配置的完整解压 trials.csv 与相应的零噪结果逐字节相同。1e−12° 的两个窄角误差仍是 1.00156240 nm、9.57746631 µε。这证明在进入估计器的扰动低于数值表示能力时，分支仍能把浮点消去解释成实验精度收益。默认 0.10/0.06 mrad 试验以及先前十二个临界点探针不受该反例影响。

在上述冻结树的独立副本中执行以下原命令，最后一列逐字节比较两个配置的全体试次数值。

```sh
python -B - <<'PY'
import csv,gzip,json,subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
base=json.loads(Path('settings.json').read_text())
with TemporaryDirectory() as td:
    root=Path(td)
    bank={}
    for span in [20,1e-6,1e-8,1e-12,1e-20]:
        for noise in [0,1e-20]:
            cfg=dict(base, sample_noise_mrad=noise, standard_noise_mrad=0,
                bias_mrad=[0], strain_ue=[400], trials=3, spans_deg=[span,100],
                narrow_deg=span, wide_deg=100)
            path=root/'c.json'
            path.write_text(json.dumps(cfg))
            out=root/(str(span)+'_'+str(noise))
            proc=subprocess.run(['python','-B','experiment.py','--config',str(path),'study','--out',str(out)],check=True,capture_output=True)
            r=next(csv.DictReader(open(out/'decisions.csv')))
            trials=gzip.open(out/'trials.csv.gz','rb').read()
            if noise==0: bank[span]=trials
            print(span,noise,r['decision'],r['narrow_d_med_nm'],r['narrow_e_med_ue'],trials==bank[span])
PY
```

## 18f74588 最终复验 · 输入分辨率与角窗病态

评审冻结提交 `18f74588a60990e27c24a1c1e11827b79b46a57c`、项目树 `0d3ac00a43fced55d38ac1aa05769ea6f776d0c1`。**结论：上节极弱正噪声导致误报的反例已修复；默认研究结论通过。** 17 组测试通过，六份默认 study 文件及两份 diagnosis 文件逐字节吻合。

对 14 组配置各取 19 次试验，每一角窗核对进入估计的 114 个校正宽度，并以 mpmath 1.3.0、85 位十进制精度对同一角度和原始扰动独立计算回归。零噪基线与 1e−20 mrad 的样品噪声、标样噪声或标样偏差在所测角窗都逐值相同。普通 20° 的精确模型返回数值地板；病态但仍可拟合的角窗返回 `numerical_conditioning_only`；退化的 1e−20° 返回 `no_valid_pair`。

| 窄角跨度 | 样品噪声（mrad） | 发生改变的宽度（窄 / 广，各 114 个） | 决定 | 85 位窄角误差中位数（nm / µε） |
|---|---:|---:|---|---:|
| 1e−12° | 1e−16 | 0 / 1 | 数值条件限制 | 0.223 / 2.11 |
| 1e−6° | 1e−15 | 65 / 73 | 数值条件限制 | 2.22e−6 / 2.10e−5 |
| 1e−6° | 1e−13 | 113 / 114 | 数值条件限制 | 0.000222 / 0.00210 |
| 1e−6° | 1e−11 | 114 / 114 | 支持 | 0.0222 / 0.210 |
| 20° | 0.1（标样另有 0.06） | 114 / 114 | 支持 | 13.0 / 152 |

另以 80 位精度计算线性回归每个观测对斜率的权重，再传播至截距与尺寸。跨度由 1e−6° 减为 1e−8° 时，32 ULP 扰动引起的斜率余量约从 1.20e−8 升至 1.20e−6，截距余量从 6.90e−9 升至 6.90e−7 rad，对应尺寸余量由 0.000318 升至 0.03186 nm。1e−12° 时截距余量约 0.00693 rad，跨过真截距 0.001733175 rad，尺寸误差已无有限局部上界。此时高精度求和的应变余量为 3018.94 µε，程序为 3018.24 µε，两者均阻止误判。32 ULP 为局部工程诊断，无法充当对所有输入、库实现和接近偏差极点情况的严格误差保证。

在该提交的项目目录实际执行：

```sh
python -B -m unittest -q
python -B experiment.py study --out /tmp/lit-b2cf-p01-cond-default
diff -qr evidence/study /tmp/lit-b2cf-p01-cond-default
python -B diagnose.py --study /tmp/lit-b2cf-p01-cond-default --out /tmp/lit-b2cf-p01-cond-diagnosis
diff -qr evidence/diagnosis /tmp/lit-b2cf-p01-cond-diagnosis
```

微扰、常规设置与灵敏度的独立计算命令如下。

```sh
python -B - <<'PY'
import csv, json, math, statistics, subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
import mpmath as mp
from bragg import angles_for_span, disturbances, peaks
from experiment import conditioning_resolution
mp.mp.dps=85
cfg=json.loads(Path('settings.json').read_text())
Q=mp.mpf
def reference(span,draw,noise,bias,std):
    theta=[Q(a)*mp.pi/360 for a in angles_for_span(span)]
    x=[mp.sin(t) for t in theta]
    if len(set(x))==1:return None
    xb=sum(x)/6; amp=Q('.9')*Q('.15406')/80
    dy=[(Q(a)*Q(noise)-Q(b)*Q(std)-Q(bias))*mp.cos(t)/1000 for (a,b),t in zip(draw,theta)]
    db=sum((v-xb)*e for v,e in zip(x,dy))/sum((v-xb)**2 for v in x)
    ahat=amp+sum(dy)/6-xb*db
    if ahat<=0 or Q('.0016')+db<0:return None
    return float(abs(Q('.9')*Q('.15406')/ahat-80)),float(abs(db)*250000)
cases=[(20,0,0,0),(1e-6,0,0,0),(1e-12,1e-20,0,0),(1e-6,0,1e-20,0),(1e-8,0,0,1e-20),(1e-12,1e-16,0,0),(1e-6,1e-15,0,0),(1e-6,1e-14,0,0),(1e-6,1e-13,0,0),(1e-6,1e-11,0,0),(1e-8,1e-13,0,0),(1e-12,1e-15,0,0),(1e-20,1e-20,0,0),(20,0.1,0.06,0)]
with TemporaryDirectory() as td:
    tmp=Path(td)
    for span,sample_noise,std,bias in cases:
        conf=dict(cfg,trials=19,spans_deg=[span,100],narrow_deg=span,wide_deg=100,strain_ue=[400],bias_mrad=[bias],sample_noise_mrad=sample_noise,standard_noise_mrad=std)
        path=tmp/'cfg.json'; path.write_text(json.dumps(conf))
        subprocess.run(['python','-B','experiment.py','--config',str(path),'study','--out',str(tmp/'out')],check=True,stdout=subprocess.DEVNULL)
        report=next(csv.DictReader(open(tmp/'out'/'decisions.csv')))
        guards=[]; crossed=[]; truth=[]
        for angle in [span,100]:
            aa=angles_for_span(angle); base=peaks(conf,aa,400,0,[(0,0)]*6)
            guards.append(conditioning_resolution(conf,base,400)); change=0; errors=[]
            for i in range(19):
                draw=disturbances(cfg['seed'],i)
                actual=peaks(conf,aa,400,bias,draw)
                change+=sum(a['corrected_rad']!=b['corrected_rad'] for a,b in zip(actual,base))
                e=reference(angle,draw,sample_noise,bias,std)
                if e is not None:errors.append(e)
            crossed.append(change)
            truth.append([statistics.median(q[j] for q in errors) for j in (0,1)] if errors else None)
        uncertainty=[a+b for a,b in zip(*guards)]
        if report['decision']=='supported':
            raw=[float(report['narrow_'+k])-float(report['wide_'+k]) for k in ('d_med_nm','e_med_ue')]
            assert all(v>g for v,g in zip(raw,uncertainty)),(span,sample_noise)
            assert all(truth[1][j]<=.8*truth[0][j] for j in (0,1)),truth
        if max(crossed)==0:assert report['decision']!='supported'
        print(span,sample_noise,std,bias,report['decision'],crossed,
              [float('%.3g'%g) for g in uncertainty],truth[0] and [float('%.3g'%v) for v in truth[0]])
PY
python -B - <<'PY'
import math
import mpmath as mp
from fractions import Fraction as F
from bragg import angles_for_span,peaks
from experiment import load_config,conditioning_resolution
from pathlib import Path
mp.mp.dps=80
cfg=load_config(Path('settings.json'))
for span in (20,1e-6,1e-8,1e-12):
    aa=angles_for_span(span); raw=peaks(cfg,aa,400,0,[(0,0)]*6)
    x=[mp.mpf(math.sin(math.radians(a/2))) for a in aa]
    avg=sum(x)/6
    sensitivity=[(u-avg)/sum((z-avg)**2 for z in x) for u in x]
    amplitude=mp.mpf(cfg['shape_factor'])*cfg['wavelength_nm']/cfg['size_nm']
    mag=max(max(r['sample_rad'],r['standard_rad']) for r in raw)
    dy=32*(math.ulp(mag)+.0016*max(math.ulp(float(v)) for v in x))
    db=dy*sum(abs(h) for h in sensitivity)
    # Intercept depends on the mean ordinate and the slope; combine conservatively.
    da=dy+abs(avg)*db
    dD=80*da/(amplitude-da) if da<amplitude else mp.inf
    real=conditioning_resolution(cfg,raw,400)
    print(span,'slope',float(db),'intercept_rad',float(da),'size_nm',float(dD),'strain_ue',float(db*250000), 'implementation',real)
PY
```
