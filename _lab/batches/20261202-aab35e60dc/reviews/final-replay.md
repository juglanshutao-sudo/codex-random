# P01—P04 V3 独立终审 · 复现与反例

评审 r_replay，数值、算法与正常 CLI 责任。目标冻结提交为 `c3a7ef9cd4ffcca501d223599754a2562b1d9a67`。本地已 checkout 的稍后整合提交为 `66269425581b3c1e1e57c042a9bb6bea2704828b`，两者四个项目与原复算器的 `git diff --name-status` 为空，这些路径的 `git status --short` 也为空。实跑环境为 Node 24.22.3、Python 3.12.14、NumPy 2.3.5 和 SciPy 1.17.0。以下数值来自本评审本机原始输出。

| 项目 | 可关闭的研究问题 | 结论标签与边界 |
|---|---|---|
| P01 | 固定边际概率与组内相关，两种同矩机制是否能选不同订位上限？ | **在声明范围内获得支持，关闭。** 给定合成候选集上 43 与 44 各自最优。两点机制无法给出所有兼容分布的最坏损失。 |
| P02 | 实值相同的实现是否能产生稳定非零错导，以及一阶通过、邻域却非解析的例子？六行旧差异能否定位？ | **在声明范围内获得支持，关闭。** 旧探针在本机仍为 exit 1，有逐端点归因。保留该历史观察，V3 独立端点、参数扫描和方向商门槛通过。 |
| P03 | 规模、度数与零关键资格相同，最少改派是否仍可大幅不同？ | **在声明范围内获得支持，关闭。** 删一条资格，相对指定原班次计成本。未研究连续撤销或现实换班时间。 |
| P04 | 19.99 与 20.01 Hz 两组 1 秒有限记录的包络误差能否相近，同时无限谱线参照明显不同？ | **在声明范围内获得支持，关闭。** 单个 Hilbert RMSE 无法作为这项近零侧带的可靠规模判据，完整波形仍可有差别。 |

## P01 · 同矩机制与小尾部

用 SciPy 的 beta-binomial PMF、binomial PMF 与全到/全缺质量直接生成团块，NumPy 卷积得到所有候选分布，按固定真实机制交叉计分。5 人团在 p=.84、ρ=.25 时两机制的均值均为 4.2、方差均为 1.344；全员到场概率分别为 .57262166016 与 .5236589568。480 条交叉记录的执行方案与真实最优人数全部吻合，三列损失指标最大绝对差 7.32×10⁻¹³。120 种设置中 7 种最优策略不同。

| 真实机制 | 执行策略 | 人数 | 执行损失 | 后悔 |
|---|---|---:|---:|---:|
|Beta|Beta|43|4.6202502869|0|
|Beta|共享混合|44|4.6259515444|.0057012575|
|共享混合|Beta|43|4.4484399826|.0388262083|
|共享混合|共享混合|44|4.4096137743|0|

实际运行 `python3 booking.py scan --compare --family shared`，CLI 返回这四行，主最优 44。另运行 `python3 booking.py scan --capacity 1 --low 1 --high 2 --p 1e-220 --rho 0 --group 1 --empty 0 --excess 1e12 --inspect 2`。逐人数输出最后一行为 `2,1e-440,1.00000000000e-428`，唯一最优为 1。可直接按两人同时到场的 p² 乘超额成本复算。旧独立器复跑的降/平/升仍为 30/89/1，团序反转的最优仍为 4/5。

## P02 · 精确端点与 V3 方向对照

原 `replay-oracles.mjs` 的文件 Git 对象仍为 `87a555bbec49f96ff13b5c65b8e28bce17d5f634`。在仓库根运行 `node _lab/batches/20261202-aab35e60dc/reviews/replay-oracles.mjs`，总返回码 1。P02 原始字段为 `stored=522, mismatch=6, max_cs_gap=0, max_dc_gap=0.004547473508864641`。六行都是 binary64 指数中心差分。旧探针在原共享 V8 的零差异记录以及本机的失败记录应同时保留。

下表“左、右变化”指本机运行相对归档的函数值 ULP 数。输入端点相同。斜率差的符号取本机减归档。

| x | k | 左端输入 | 右端输入 | 左变化 | 右变化 | 中心斜率差 |
|---:|---:|---|---|---:|---:|---:|
|−2|8|−2.00000001|−1.99999999|+1|0|−2.710505431213761e−12|
|−2|13|−2.0000000000001|−1.9999999999999|+1|0|−2.710505431213761e−7|
|2|5|1.99999|2.00001|0|+1|+2.2737367544323206e−8|
|2|6|1.999999|2.000001|0|−1|−2.2737367544323206e−7|
|2|8|1.99999999|2.00000001|+1|0|−2.2737367544323206e−5|
|2|10|1.9999999999|2.0000000001|+1|−1|−.004547473508864641|

最大行的两个 ULP 各为 4.547473508864641e−13。按两个函数差之差除以 2h，其放大量解释了整个斜率差。x=−2 的 k=4、5 也有斜率差，仍在原门槛内。另有两行函数端点有变化而斜率结果相同。六行两个版本的完整 F−/F+ 十六进制与斜率见文末机器输出。

独立遍历 522 行的归档／本机两份 CSV。相同 x、h 舍入到相同左右实轴输入。指数端点逐一与 100 位 Decimal 计算值比较，各自最多差 1 ULP。两套中心斜率必须以自身原始 F−/F+ 按指定精度**逐位**复原。任何不伴随端点变化的中心斜率偏移均会被检出。观察到的斜率差再以有理数精确重算端点差之差除以 2h，然后只计最后商自身的舍入。该定位没有把 .005 绝对容差引入其它数据。

V3 新的 1740 行按两个代数预测直接检查。相同实轴两路端点与中心差分逐行相等，虚方向 B 相对预测的最大绝对误差为 binary64 8.881784197001252e−16、binary32 2.384185791015625e−7。额外取 x=.75、α=−1.5、k=20，tilted 的真值 1.5 而 B=0；invisible 的真值和 B 均为 1.5。在 y=.125 时，invisible 的实／虚方向商为 1.5+.25i 和 1.5−1.25i，距离 1.5，y=0 时二者相同。参数扫描只能报告指定网格；族的非解析结论需要其显式表达式。

实际运行 `python3 verify.py` 返回 0，含 V2 下溢、作者的错误注入、V3 1740 行字节一致及两个新方向商。额外点的正常 CLI 为 `node cli.js point --case invisible --alpha -1.5 --x 0.75 --k 20`，同参数换为 tilted 可核对另一路。

## P03 · 独立图计数与同数量反例

从环长度直接生成邻接表，经普通 `python3 matching.py <图.json>` 调用产品。另按已占岗位掩码累计所有满班的数量，逐删后应恰好剩一半。撤销基准边迫使所在环全部改派，故最小成本为该环长度；撤销未用边成本为零。对归档 24 条删除逐项核对规模、成本、路径边数和前后满班数量。六人单环的六条基准删除成本全为 6，路径 11 边，满班数 2→1；三个二人环的成本全为 2，路径 3 边，满班数 8→4。

额外固定到 8 人、度数全为 2、基准一致，连删除前后的满班数量也相同。环长 2+6 的逐基准撤销成本为 [2,2,6,6,6,6,6,6]，环长 4+4 为 [4,4,4,4,4,4,4,4]。两图每次删除均从四份满班减至两份，单靠“可选班次数量”仍无法判断改派成本。这两图合计另测 32 条实际删除。

原位集 DP 脚本 `python3 _lab/batches/20261202-aab35e60dc/reviews/replay-p03.py` 返回 0。36 个随机图的删除次数分别为 191、154、186，总计 531；64 人长环返回 [64 个岗位,64 人改派,127 条路径边]。原 Hungarian 扫描 14,352 次删除的归档差异仍为 0。

## P04 · 有限观察窗与过零侧带

使用 SciPy Hilbert 变换重建有限记录，对照解析参考的独立恒等式。令 C 为载波相位、M 为调制相位、a 为真包络、s=sign(fc−fm)，无限解析信号实部即观测，虚部等于 a sin C−(1−s)m sin(C−M)/2。已知频率拟合另走 NumPy 最小二乘。58 个设置分别比对 7 个全段／内部 RMSE，最大差 4.69×10⁻¹³。两条 1 秒记录的 2048 个样点逐一对照时间、观测、真值及三种估计，最大差 2.15×10⁻¹⁴。

| 记录时长 | fm | 有限 Hilbert 对真值 RMSE | 无限谱线对真值 RMSE |
|---:|---:|---:|---:|
|1 秒|19.99|.216202496740|6.84e−17|
|1 秒|20.01|.216205933968|.436308192830|
|100 秒|19.99|2.39e−13|6.38e−17|
|100 秒|20.01|.307700643212|.307700643212|

100 秒的四个相位差和两种频率中，本参考的有限／无限幅值最大 RMSE 为 2.51e−13。归档对应量约 5.25e−13，处于浮点计算次序影响的尺度。两条 1 秒 RMSE 之间相差约 3.44e−6，报告的“接近”并非相等。旧时域卷积还复现 31 点反例，裁去两端各 7 点使内部误差高于全段。

实际运行 `node cli.js boundary --out <新目录>`，得到 CSV、配对样点、图和验证 JSON。新导出的两张 CSV 与归档分别有 332、2180 个数值字符串末位不同；逐字段比较最大绝对差分别为 6.00e−15（条件数）与 1.12e−15（单样点 Hilbert 幅值）。本项结论有独立数值对照，不以外观或字节相同判定。

## 附录 · 复跑命令和独立原始输出

在含四个项目的仓库根目录执行。脚本从本报告唯一 Python 代码块提取，读源码与归档，并在系统临时目录生成 CLI 需要的图。P02 的“特定六行”断言明确针对本次 Node 24.22.3 数学库；更换运行时应记录实际端点清单，保留历史结果。

```sh
review=/path/to/review-replay-final.md
script=$(mktemp)
python3 -c 'from pathlib import Path; import sys; Path(sys.argv[2]).write_text(Path(sys.argv[1]).read_text().split("\x60\x60\x60python\n",1)[1].split("\n\x60\x60\x60",1)[0])' "$review" "$script"
python3 "$script"
```

```text
P01 {"rows": 480, "diff_conditions": 7, "max_score_gap": 7.314149286230531e-13, "primary": [["beta", "beta", 43, 4.6202502868717366, 0.0], ["beta", "shared", 44, 4.625951544354186, 0.005701257482449762], ["shared", "beta", 43, 4.448439982597346, 0.0388262082845765], ["shared", "shared", 44, 4.40961377431277, 0.0]], "group5_mean_variance_pr_all": [[4.199999999999996, 1.3439999999999994, 0.5726216601599994], [4.199999999999999, 1.3439999999999999, 0.5236589568]]}
P02 {"local_ulp_to_decimal": 1.0, "equal_quotient_endpoint_shifts": 2, "rows": 522, "six": [{"x": -2.0, "k": 8, "xMinus": "-2.00000001", "xPlus": "-1.99999999", "Fminus": ["0x1.5fc20f54f2e81p-12", "0x1.5fc20f54f2e82p-12"], "Fplus": ["0x1.5fc2112d120e2p-12", "0x1.5fc2112d120e2p-12"], "duMinus": 1, "duPlus": 0, "stored": 0.0013418505049505106, "local": 0.0013418505022400051, "signedGap": -2.710505431213761e-12}, {"x": -2.0, "k": 13, "xMinus": "-2.0000000000001", "xPlus": "-1.9999999999999", "Fminus": ["0x1.5fc2104101e03p-12", "0x1.5fc2104101e04p-12"], "Fplus": ["0x1.5fc2104103156p-12", "0x1.5fc2104103156p-12"], "duMinus": 1, "duPlus": 0, "stored": 0.0013408870368214476, "local": 0.0013406159862783262, "signedGap": -2.710505431213761e-07}, {"x": 2.0, "k": 5, "xMinus": "1.99999", "xPlus": "2.00001", "Fminus": ["0x1.749ad70c8fbeep+11", "0x1.749ad70c8fbeep+11"], "Fplus": ["0x1.74a278a6526e7p+11", "0x1.74a278a6526e8p+11"], "duMinus": 0, "duPlus": 1, "stored": 11923.831951412465, "local": 11923.831951435202, "signedGap": 2.2737367544323206e-08}, {"x": 2.0, "k": 6, "xMinus": "1.999999", "xPlus": "2.000001", "Fminus": ["0x1.749e4626670c4p+11", "0x1.749e4626670c4p+11"], "Fplus": ["0x1.749f0982941d1p+11", "0x1.749f0982941d0p+11"], "duMinus": 0, "duPlus": -1, "stored": 11923.83194870672, "local": 11923.831948479346, "signedGap": -2.2737367544323206e-07}, {"x": 2.0, "k": 8, "xMinus": "1.99999999", "xPlus": "2.00000001", "Fminus": ["0x1.749ea6da61317p+11", "0x1.749ea6da61318p+11"], "Fplus": ["0x1.749ea8ce805cfp+11", "0x1.749ea8ce805cfp+11"], "duMinus": 1, "duPlus": 0, "stored": 11923.831880267244, "local": 11923.831857529876, "signedGap": -2.2737367544323206e-05}, {"x": 2.0, "k": 10, "xMinus": "1.9999999999", "xPlus": "2.0000000001", "Fminus": ["0x1.749ea7d1f09efp+11", "0x1.749ea7d1f09f0p+11"], "Fplus": ["0x1.749ea7d6f0eedp+11", "0x1.749ea7d6f0eecp+11"], "duMinus": 1, "duPlus": -1, "stored": 11923.83479065029, "local": 11923.83024317678, "signedGap": -0.004547473508864641}], "other": [[-2.0, 4], [-2.0, 5]], "alpha_rows": 1740, "alpha_max": {"binary64": 8.881784197001252e-16, "binary32": 2.384185791015625e-07}, "off_grid": {"tilted": [[0, [1.5, 0], [0, 0], 1.5], [0.125, [1.5, 0.25], [0, 0.25], 1.5]], "invisible": [[0, [1.5, 0], [1.5, 0], 0], [0.125, [1.5, 0.25], [1.5, -1.25], 1.5]]}}
P03 {"ring": {"deletions": 12, "diagonal_costs": [6, 6, 6, 6, 6, 6], "full_before_after": [2, 1]}, "pairs": {"deletions": 12, "diagonal_costs": [2, 2, 2, 2, 2, 2], "full_before_after": [8, 4]}, "two_six": {"deletions": 16, "diagonal_costs": [2, 2, 6, 6, 6, 6, 6, 6], "full_before_after": [4, 2]}, "two_fours": {"deletions": 16, "diagonal_costs": [4, 4, 4, 4, 4, 4, 4, 4], "full_before_after": [4, 2]}}
P04 {"boundary_rows": 58, "metrics_per_row": 7, "max_metric_gap": 4.689896839994846e-13, "samples": 2048, "max_sample_gap": 2.142730437526552e-14, "comparison": [[1.0, 19.99, 0.21620249674004177, 6.840619790452735e-17], [1.0, 20.01, 0.21620593396787602, 0.4363081928302026], [100.0, 19.99, 2.393274519234166e-13, 6.384159494255675e-17], [100.0, 20.01, 0.30770064321187446, 0.3077006432118608]], "max100_fft_line": 2.5091832095098634e-13}
```

<details><summary>用于本轮复验的独立 Python 程序</summary>

```python
import csv, functools, io, json, math, subprocess, tempfile
from pathlib import Path
from decimal import Decimal, localcontext
from fractions import Fraction
import numpy as np
from scipy.signal import hilbert
from scipy.stats import binom, betabinom

ROOT = Path.cwd()
dirs = [next(ROOT.glob(f"*--aab35e--p0{i}")) for i in range(1, 5)]
def table(p):
    return list(csv.DictReader(Path(p).open()))
def cli(i, *args):
    return subprocess.check_output(args,cwd=dirs[i-1],text=True)

# P01. Use independent SciPy group distributions, convolve and score all policies.
@functools.lru_cache(None)
def block(n,p,r,fam):
    k=np.arange(n+1)
    independent=binom.pmf(k,n,p)
    if r==0: return independent
    shared=(k==0)*(1-p)+(k==n)*p
    if fam=="shared" or r==1: return independent*(1-r)+r*shared
    return betabinom.pmf(k,n,p*(1/r-1),(1-p)*(1/r-1))
@functools.lru_cache(None)
def costs(p,g,r,e,x,fam):
    out=[]
    for n in range(34,61):
        d=np.ones(1)
        for h in [g]*(n//g)+([n%g] if n%g else []):
            d=np.convolve(d,block(h,p,r,fam))
        k=np.arange(n+1)
        out.append(d@(e*np.maximum(40-k,0)+x*np.maximum(k-40,0)))
    return np.array(out)
cross=table(dirs[0]/"data/family-cross.csv")
changed=set(); md=0.; primary=[]
for r in cross:
    params=(float(r["p"]),int(r["group"]),float(r["rho"]),float(r["empty"]),float(r["excess"]))
    real=costs(*params,r["true_family"]); chosen=costs(*params,r["chosen_family"])
    a,b=real.argmin(),chosen.argmin()
    assert a+34==int(r["true_best_bookings"]) and b+34==int(r["chosen_bookings"])
    md=max(md,*(abs(v-float(r[k])) for k,v in (("executed_loss",real[b]),("true_minimum",real[a]),("regret",real[b]-real[a]))))
    if a!=b: changed.add(params)
    if params==(.84,5,.25,1,5): primary.append([r["true_family"],r["chosen_family"],int(b+34),real[b],real[b]-real[a]])
assert md<1e-11 and len(changed)==7 and len(cross)==480
k=np.arange(6)
mom=[]
for fam in ("beta","shared"):
    d=block(5,.84,.25,fam); mean=d@k; var=d@((k-mean)**2)
    mom.append([mean,var,d[-1]])
assert np.allclose(mom[0][:2],mom[1][:2],atol=1e-13,rtol=0) and mom[0][2]-mom[1][2]>.04
print("P01",json.dumps(dict(rows=len(cross),diff_conditions=len(changed),max_score_gap=md,primary=primary,group5_mean_variance_pr_all=mom)))

# P02. Rebuild each real endpoint and its quotient, then identify cross-runtime endpoint bit differences.
frozen=table(dirs[1]/"evidence/grid.csv")
local=list(csv.DictReader(io.StringIO(cli(2,"node","cli.js","sweep","--matrix"))))
selected=[]; other=[]; equal_quotient=[]; maxulps=0
for a,b in zip(frozen,local,strict=True):
    p=a["precision"]; Q=float if p=="binary64" else (lambda v:float(np.float32(v)))
    h=Q(float("1e-"+a["k"])); x=Q(float(a["x"]))
    df=[]
    for row in (a,b):
        assert row["case"]==a["case"] and row["k"]==a["k"] and float(row["x"])==x
        vals=[]
        for endpoint,u in (("fminus",Q(x-h)),("fplus",Q(x+h))):
            assert float(row["x_left" if endpoint=="fminus" else "x_right"])==u
            v=float(row[endpoint+"_a"])
            assert v==float(row[endpoint+"_b"])
            if a["case"]=="exponential":
                with localcontext() as ctx:
                    ctx.prec=100
                    ideal=Q(float((4*Decimal.from_float(u)).exp()))
                spacing=math.ulp(ideal) if p=="binary64" else float(np.spacing(np.float32(ideal)))
                ulps=abs(v-ideal)/spacing
                maxulps=max(maxulps,ulps)
                assert ulps<=1
            else: assert v==(Q(u*u) if a["case"]=="square" else abs(u))
            vals.append(v)
        assert Q(Q(vals[1]-vals[0])/Q(2*h))==float(row["central_a"])==float(row["central_b"])
        df.append(vals)
    if df[0]!=df[1]:
        fs,fl=float(a["central_a"]),float(b["central_a"])
        delta=[df[1][i]-df[0][i] for i in (0,1)]
        ideal=float((Fraction(delta[1])-Fraction(delta[0]))/(2*Fraction(h)))
        assert abs((fl-fs)-ideal)<=math.ulp(fl)+math.ulp(fs)
        dif={"x":x,"k":int(a["k"]),"xMinus":a["x_left"],"xPlus":a["x_right"],"Fminus":[v[0].hex() for v in df],"Fplus":[v[1].hex() for v in df],"duMinus":int(delta[0]/math.ulp(df[0][0])),"duPlus":int(delta[1]/math.ulp(df[0][1])),"stored":fs,"local":fl,"signedGap":fl-fs}
        if fs == fl:
            equal_quotient.append((x,a["k"])); continue
        # Same unchanged old oracle predicate with the independently reconstructed local value as argument a.
        (selected if abs(fs-fl)>=2e-13*max(1,abs(fl)) else other).append(dif)
# Six specific failures characterize the current Node 24.22.3 build.
assert [(d["x"],d["k"]) for d in selected]==[(-2,8),(-2,13),(2,5),(2,6),(2,8),(2,10)]
assert len(other)==2 and maxulps==1
# Control: changing even one rounded quotient bit without moving endpoints is detectable.
bad=next(r for r in frozen if r["case"]=="exponential" and r["x"]=="2" and r["k"]=="10" and r["precision"]=="binary64")
central=(float(bad["fplus_a"])-float(bad["fminus_a"]))/(2*float(bad["h"]))
assert central==float(bad["central_a"])
assert math.nextafter(central, math.inf)!=central
alpha=table(dirs[1]/"evidence/alpha-grid.csv"); maxalpha={}
for r in alpha:
    v=2*float(r["x"])+(float(r["alpha"]) if r["case"]=="tilted" else 0)
    p=r["precision"]; err=abs(float(r["cs_b"])-v)
    assert err<=4*(2**(-23 if p=="binary32" else -52))*max(1,abs(2*float(r["x"])),abs(float(r["alpha"])))
    assert all(r[k+"_a"]==r[k+"_b"] for k in ("fplus","fminus","central"))
    maxalpha[p]=max(maxalpha.get(p,0.),err)
di={}
for name in ("tilted","invisible"):
    r=json.loads(cli(2,"node","cli.js","point","--case",name,"--alpha","-1.5","--x","0.75","--k","20"))
    di[name]=[[row["y"],row["dx"],row["di"],row["gap"]] for row in r["directional"]]
    if name=="tilted": assert di[name][1][1:]==[[1.5,.25],[0.,.25],1.5]
    if name=="invisible": assert di[name][1][1:]==[[1.5,.25],[1.5,-1.25],1.5]
    assert r["point"]["cs_b"]==(0 if name=="tilted" else 1.5)
print("P02",json.dumps(dict(local_ulp_to_decimal=maxulps,equal_quotient_endpoint_shifts=len(equal_quotient),rows=len(frozen),six=selected,other=[(r["x"],r["k"]) for r in other],alpha_rows=len(alpha),alpha_max=maxalpha,off_grid=di)))

# P03. Count full permutations by subset DP; graph CLI supplies changes and the path.
def full_count(options, drop):
    @functools.lru_cache(None)
    def dp(i,used):
        if i==len(options): return 1
        return sum(dp(i+1,used|1<<j) for j in options[i] if not (used>>j)&1 and (i,j)!=drop)
    return dp(0,0)
def graphs(cycles):
    pos=0; options=[]
    for c in cycles:
        options.extend([[pos+j,pos+(j+1)%c] for j in range(c)])
        pos+=c
    return options
def examine(cycles):
    o=graphs(cycles); n=len(o)
    d={"left":[str(i) for i in range(n)],"right":[str(i) for i in range(n)],"edges":[[i,j] for i,js in enumerate(o) for j in js],"baseline":[[i,i] for i in range(n)]}
    with tempfile.NamedTemporaryFile(mode="w",suffix=".json") as f:
        json.dump(d,f);f.flush()
        z=json.loads(cli(3,"python3","matching.py",f.name))
    counts=full_count(o,None); records={}
    for e in z["deletions"]:
        i,j=e["edge"]; expected=next(c for lo,c in zip(np.cumsum([0]+list(cycles)),cycles) if lo<=i<lo+c) if i==j else 0
        assert e["cost"]==expected and e["loss"]==0 and e["size"]==n and len(e["path"])==max(0,2*expected-1)
        surviving=full_count(o,(i,j)); assert surviving*2==counts
        records[i,j]=(e["cost"],len(e["path"]),counts,surviving)
    return records
structures={shape:examine(t) for shape,t in (("ring",(6,)),("pairs",(2,2,2)),("two_six",(2,6)),("two_fours",(4,4)))}
for r in table(dirs[2]/"evidence/structure.csv"):
    assert structures[r["structure"]][int(r["employee"]),int(r["job"])]==tuple(int(r[k]) for k in ("changed_original","path_edges","full_matchings_before","full_matchings_after"))
print("P03",json.dumps({name:{"deletions":len(result),"diagonal_costs":[v[0] for (i,j),v in result.items() if i==j],"full_before_after":result[0,0][2:]} for name,result in structures.items()}))

# P04. External analytic signal and independent signed-sideband identity; direct ordinary least squares.
def metrics(r):
    p={k:float(v) for k,v in r.items()}; n=int(p["n"]); t=np.arange(n)/p["fs"]
    C=2*np.pi*p["fc"]*t+p["pc"]; M=2*np.pi*p["fm"]*t+p["pm"]
    truth=1+p["m"]*np.cos(M); sig=truth*np.cos(C); fft=np.abs(hilbert(sig))
    pref=np.sign(p["fc"]-p["fm"])
    line=np.hypot(sig,truth*np.sin(C)-(1-pref)*p["m"]/2*np.sin(C-M))
    phi=M-p["pm"]; bases=np.array([np.ones(n),np.cos(phi),np.sin(phi)]).T
    fit=bases@np.linalg.lstsq(np.cos(C)[:,None]*bases,sig,rcond=None)[0]
    out={}; drop=int(n*p["trim"])
    for name,dist in (("fft_truth",fft-truth),("line_truth",line-truth),("fft_line",fft-line),("fit_truth",fit-truth)):
        out[name+"_all"]=np.sqrt(np.mean(dist**2))
        if name!="fit_truth": out[name+"_inner"]=np.sqrt(np.mean(dist[drop:n-drop]**2))
    return out,np.array([t,sig,truth,fft,line,fit]).T
bounds=table(dirs[3]/"evidence/v3/boundary.csv"); mdev=0; main=[]; hmax=0; points={}; npoints=0; samperr=0
for r in bounds:
    out,waves=metrics(r)
    mdev=max(mdev,*(abs(v-float(r[k])) for k,v in out.items()))
    if float(r["fs"])==1024 or (float(r["seconds"])==100 and math.isclose(float(r["phase_difference_pm_minus_pc"]),math.pi/2)):
        main.append([float(r["seconds"]),float(r["fm"]),out["fft_truth_all"],out["line_truth_all"]])
    if float(r["seconds"])==100: hmax=max(hmax,out["fft_line_all"])
    if float(r["fs"])==1024: points[float(r["fm"])]=waves
for r in table(dirs[3]/"evidence/v3/paired-samples.csv"):
    v=points[float(r["fm"])][int(r["sample"])]
    samperr=max(samperr,*(abs(val-float(r[k])) for k,val in zip(("time_s","observed","truth","fft_abs","line_abs","estimate"),v)))
    npoints+=1
assert len(bounds)==58 and npoints==2048 and mdev<1e-10 and samperr<1e-10
print("P04",json.dumps(dict(boundary_rows=len(bounds),metrics_per_row=7,max_metric_gap=mdev,samples=npoints,max_sample_gap=samperr,comparison=main,max100_fft_line=hmax)))
```

</details>

## 最终补丁复验 · e0a47b4

本次检出并复验 `e0a47b45686b0823360fb44fb6012c313462678e`。P01、P02、P04 的三项补丁均通过独立数值对照，关闭对应问题。沿用上文声明的模型、任务和原判据；P03 先前的算法审查结论继续适用。

**P01 高阶损失差。** 给一团 n 人、容量 n−1、候选 n−1 与 n，取两种成本均为 1、共享权重 1/2。新增一人使损失变化 −p+2P(全到)，而 P(全到)=(p+pⁿ)/2，故多接一人的后悔精确为 pⁿ。两人且 p=1e−100 时，Beta 与共享两模型的 CLI 均给 1e−200。再将 n 改为 3、p 改为 1e−137，得 1e−411；n=7、p=1e−100 得 1e−700。这四个数均与独立 Fraction 对照完全相等。公布的相对并列规则仍将相邻两个订位数列为并列，逐候选绝对后悔保留差异。

**P02 超出 binary64 的相对误差。** 经正常 point JSON、sweep CSV 及 Chromium 下载复验。原反例 x=5e−324、α=1、k=20 返回科学记数文本 1.012011266537e+323，浏览器读数为“绝对误差 1 · 相对 1.0120e+325%”。下载含 29 行，k=20 字段与 JSON 一致。额外负值对照 x=−1e−323、α=−7.5 返回 3.795042249512e+323；可表示对照 x=1e−308、α=1 返回数值 5e+307。将真实二进制分母与估值转换为 100 位 Decimal 独立作比，三个输出与其分别相差 4.42e−13、1.96e−14、9.07e−17（相对误差），与输出保留的有效位数一致。

**P04 长历元。** 针对每个原始样点，先按十进制频率构成精确 Fraction 周数并取模，再以 75 位 mpmath 求正弦与余弦。对照正常 CLI 导出的干净观测、真包络、无限谱线幅值及三个已导出实部分量之和。原 64 点案例 fc=347.71、fm=59.97、fs=1024、start=9,999,999，从首点到末点的最大观测差 2.00e−14。另取 fs=1000.125、start=10,000,000、N=97，分别令 (fc,fm)=(75.333333,112.000001)、(112.000001,112.000001)，检验负下侧带及 DC 两个分支。两组全部样点最大观测差为 6.67e−15、1.59e−14，四项比较在三组 258 点上的最大差为 2.00e−14。这里的参考验证合成记录起点和侧带的相位约定。

独立脚本从仓库根执行 `PYTHONDONTWRITEBYTECODE=1 python3 patch.py`。以下附可抽取的脚本（第二个代码块的语言标记为 `py`）及逐组原始输出。P02 实际浏览器经本机回环端口读取项目网页。

```text
P01 [["shared", 2, "1e-100", "1e-200"], ["beta", 2, "1e-100", "1e-200"], ["shared", 3, "1e-137", "1e-411"], ["shared", 7, "1e-100", "1e-700"]]
P02 {"cases": [{"x": "5e-324", "a": "1", "kind": "str", "reported": "1.012011266537e+323", "err": "4.41604014007411658955847971312923938940057170762255671044354941157820927168097235196174E-13"}, {"x": "-1e-323", "a": "-7.5", "kind": "str", "reported": "3.795042249512e+323", "err": "1.95239221110851156089495686974160086006653116777807757528583625094762129507642665447732E-14"}, {"x": "1e-308", "a": "1", "kind": "float", "reported": 5e+307, "err": "9.06733746627515380045295112659679543062927749506683521186589977829763314693889714048E-17"}], "browser": "绝对误差 1 · 相对 1.0120e+325%", "download": 29}
P04 [["1024", "347.71", "59.97", 9999999, 64, [0.21477978548078278, -0.2650613053206584, -1.0853123719306512], [1.9984014443252818e-14, 1.5543122344752192e-15, 7.993605777301127e-15, 1.9165224962591765e-14]], ["1000.125", "75.333333", "112.000001", 10000000, 97, [0.41008980916118837, -0.4110415811406656, -1.179945230670485], [6.661338147750939e-15, 5.662137425588298e-15, 7.327471962526033e-15, 1.049160758270773e-14]], ["1000.125", "112.000001", "112.000001", 10000000, 97, [1.42882478190168, -0.41776777065612253, 0.46938941343067475], [1.587618925213974e-14, 5.662137425588298e-15, 2.6645352591003757e-15, 9.270362255620057e-15]]]
```

<details><summary>三项最终补丁的独立复验程序</summary>

```py
import csv, io, json, math, re, subprocess, tempfile
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
from mpmath import mp
from playwright.sync_api import sync_playwright
mp.dps=75
root=Path.cwd()
p1,p2,p4=[next(root.glob("*--aab35e--"+s)) for s in ("p01","p02","p04")]
def run(d,*args):
    return subprocess.check_output(args,cwd=d,text=True)
def booking(n,rate):
    vals=[]
    for family in ("shared","beta") if n==2 else ("shared",):
        out=run(p1,"python3","booking.py","scan","--capacity",str(n-1),"--low",str(n-1),"--high",str(n),"--group",str(n),"--p",rate,"--rho",".5","--empty","1","--excess","1","--family",family,"--inspect",str(n))
        reg=re.search(r"该订位相对最低损失的后悔 (\S+)",out)[1]
        assert Fraction(reg)==Fraction(rate)**n and f"团体最优上限 {n-1} {n} " in out
        vals.append([family,n,rate,reg])
    return vals
print("P01",json.dumps(booking(2,"1e-100")+booking(3,"1e-137")+booking(7,"1e-100")))
def relative(x,a):
    args=("--case","tilted","--x",x,"--alpha",a)
    row=json.loads(run(p2,"node","cli.js","point",*args,"--k","20"))["point"]
    series=list(csv.DictReader(io.StringIO(run(p2,"node","cli.js","sweep",*args))))
    s=row["cs_relative_b"]
    with localcontext() as ctx:
        ctx.prec=100
        denom=Decimal.from_float(float(row["truth"]))
        exact=abs((Decimal.from_float(float(row["cs_b"]))-denom)/denom)
        dev=abs(Decimal(str(s))/exact-1)
    assert str(s)==series[18]["cs_relative_b"] and len(series)==29
    assert dev<Decimal('5e-13')
    return dict(x=x,a=a,kind=type(s).__name__,reported=s,err=str(dev))
rs=[relative("5e-324","1"),relative("-1e-323","-7.5"),relative("1e-308","1")]
assert [r["kind"] for r in rs]==["str","str","float"]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
with ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=p2)) as srv, sync_playwright() as pw:
    Thread(target=srv.serve_forever,daemon=True).start()
    b=pw.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"])
    page=b.new_page();page.goto(f"http://127.0.0.1:{srv.server_port}/")
    page.locator("#case").select_option("tilted");page.locator("#x").fill("5e-324");page.locator("#x").press("Tab")
    line=page.locator("#eb").inner_text()
    assert "e+325%" in line and "Infinity" not in line
    with page.expect_download() as dl:page.locator("#download").click()
    with open(dl.value.path()) as f: exported=list(csv.DictReader(f))
    assert len(exported)==29 and exported[18]["cs_relative_b"]==rs[0]["reported"]
    b.close(); srv.shutdown()
print("P02",json.dumps(dict(cases=rs,browser=line,download=len(exported)),ensure_ascii=False))
def late(fs,fc,fm,start,n):
    c,m,s=map(Fraction,(fc,fm,fs)); e=[0.,0.,0.,0.]; samples=[]
    with tempfile.TemporaryDirectory() as td:
        dest=Path(td)/"case";run(p4,"node","cli.js","case","--fs",fs,"--fc",fc,"--fm",fm,"--n",str(n),"--start",str(start),"--out",str(dest))
        rows=list(csv.DictReader((dest/"waves.csv").open()))
    def angle(f,j,phi):
        cycle=(f*j/s)%1
        return 2*mp.pi*cycle.numerator/cycle.denominator+mp.mpf(phi)
    for row in rows:
        j=int(row["sample"]);C=angle(c,j,".2");M=angle(m,j,".3")
        truth=1+mp.mpf(".6")*mp.cos(M); x=truth*mp.cos(C)
        line=abs(mp.mpc(x,truth*mp.sin(C)-(1-int(c>m)+int(c<m))*mp.mpf(".3")*mp.sin(C-M)))
        re=sum(float(row[k]) for k in ("carrier_real","upper_real","lower_real"))
        for i,(a,b) in enumerate([(x,float(row["x_clean"])),(truth,float(row["a_truth"])),(line,float(row["line_abs"])),(x,re)]):e[i]=max(e[i],abs(float(a)-b))
        if j-start in (0,31,n-1):samples.append(float(row["x_clean"]))
    assert len(rows)==n and max(e)<2e-13
    return [fs,fc,fm,start,n,samples,e]
results=[late("1024","347.71","59.97",9999999,64),late("1000.125","75.333333","112.000001",10000000,97),late("1000.125","112.000001","112.000001",10000000,97)]
print("P04",json.dumps(results))
```

</details>
