# P01 独立评审 A · 热阻与探头布置

**判定：需要修正并复验。** 默认方案的解析秩和区间宽度成立。工具在合法的冷却端测点上违反其自身的恒温边界条件，可能误导实际记录的拟合。

审查版本为 V1，提交 `9cc3d20bbbdddd8d12af172b06e40a76eff75e56`。评审者为独立的文献与科学结论评审 A，未参加实现。初审时四项产品及任务书对该提交的只读差异为空。复核时逐一用该提交的 Git blob ID 核实本项目 30 个文件的临时副本；下列命令从项目目录执行。

## 来源与证据强度

Sandia §3.5.2 式 3.99 支持界面热流与温差成正比，§3.5 同时要求法向通量连续。Le Meur 与 Bourouga 的实际双侧探头实验联合估计接触热阻和界面产热分配，支持测量窗口会影响辨识；它没有检验本文的外侧散热热阻 B。Raue 等用固定一个参数后重估其他参数的剖面区分辨识问题。这里能够单独验证的是一维串联热阻网络的解析可辨识性，以及指定合成观测下的表现。[Sandia 原手册](https://www.sandia.gov/files/sierra/Aria_Users_5_26/theory/interface_cond.html) · [Le Meur 与 Bourouga](https://www.tandfonline.com/doi/full/10.1080/17415970903036777) · [Raue 等](https://academic.oup.com/bioinformatics/article/25/15/1923/213246)

复核了 `v0.py`、`thermal.py`、`inverse.py`、`experiment.py` 与 `evidence/observations.csv`、`fits.csv`。同侧平台两行灵敏度相同，跨侧第二行只含 B。跨侧温差消去 B；独立的两个探头各有 16 次读数，故此内点下 R 的正态区间全宽可直接由 `2 × 1.959964 × (0.08/250) × sqrt(2/16)` 算得 0.00044348922379 m²·K/W。按原读数重算 40 个估计得到 35 次覆盖，与存档相符。在本组同方差无偏高斯模型内，此闭式区间的内点参考覆盖为 95%，40 批中的 35/40 是有限重复统计量。单次实验持续时间未配平，面向真实探头的应用还依赖噪声、热流与物性校准。

```sh
python -B verify.py --evidence evidence -v
python -B - <<'PY'
import csv
from statistics import mean
rows=list(csv.DictReader(open('evidence/observations.csv')))
fit=list(csv.DictReader(open('evidence/fits.csv')))
w=2*1.959963984540054*.08/250*(2/16)**.5
coverage=0
for i in range(40):
    a=[v for v in rows if (v['regime'],v['stage'],v['side'],int(v['replicate']))==('design','plateau','cross',i)]
    r=mean(float(v['probe1_K'])-float(v['probe2_K']) for v in a)/250 - ((.012-.004)/1.8+.018/3-(.030-.016)/3)
    coverage+=abs(r-.004)<=w/2
print(w,coverage)
for reg in ('design','weak'):
    a,b=[{v['replicate']:float(v['width_m2K_W']) for v in fit if (v['regime'],v['stage'],v['side'])==(reg,'transient',side) and v['width_m2K_W']} for side in ('same','cross')]
    both=a.keys() & b.keys()
    print(reg,len(a),len(b),len(both),sum(b[i]<a[i] for i in both))
PY
```

输出为 6 项原测试通过；宽度 0.00044348922379，覆盖数 35。主条件 `40 40 40 40`，跨侧在每对均较窄。弱激励为 `4 4 0 0`，两组各自的四个成功重复完全错开，宽度中位数的比较有选择效应。建议正文直接给出交集为零，使读者知道为何无法作逐对的弱激励宽度判断。

## 可复现的边界错误

```sh
python -B - <<'PY'
import json
from thermal import Slab,validate
c=json.load(open('example.json'))
c['cross_probes_m']=[.004,sum(c['thickness_m'])]
validate(c)
for n in (2,12,24):
    print(n,Slab(c,n,c['cross_probes_m'],[150]).response(.004,0,250)[0,1])
PY
```

在 150 s、250 W/m²，冷端温升分别为 −0.02553997645、−0.00012341941、−0.00001544221 K。B=0 给出与环境直接接触的恒温面，正确冷端温升在任何时刻都等于零。误差来自 `Slab.__init__` 将最后两个体中心线性外推到边界；收支测试只检查单元热量，未检查输出测温算子。正问题容许该坐标和 B=0，当前拟合也实际在优化中比较 B=0，问题会进入外部记录工作流。

**修正及复验条件。** 在边界测点用实际离散边界关系恢复面温。冷端应满足面温升等于 B 乘末端通量，热端应使用指定的面热流。对任意批准的网格，重跑上述 B=0 样例并验证全部时刻为零、有限 B 时与同一网格的边界通量一致。再跑现有六项测试、原始主条件与弱激励比较。边界改动预计不会改变本项默认的两支内侧测点结论。
