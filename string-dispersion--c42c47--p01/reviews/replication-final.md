# V3 独立复验 · 误差阶与选网结果

冻结提交 `6ab0998ce5c49115db50f317101864754b18dbaf`，评审人 `/root/research_replication`，Linux x86_64、Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8。独立副本根目录为 `/tmp/c42-final-independent.rxcpyhwl`。以初审报告中的 `git ls-tree` 与 `git cat-file blob` 流程从该提交提取完整目录，工作树仅写本报告。在临时副本中执行下列命令，绘图缓存也指向临时目录。

```sh
export OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg
# 执行本项目初审报告中保留的独立 Python 实验
python - <<'PY'
s = open('reviews/replication-initial.md').read().split("python - <<'PY'\n")[1].split("\nPY\n")[0]
exec(s)
PY
```

## 原反例与正式产物

平滑映射 x(s)=s+0.095 sin(2πs) 下，第 2 模态的半混合误差继续为 +8.721701410e−4、+2.448298696e−4、+6.286462179e−5、+1.581947486e−5。最后一次加密 N=64→128 的阶为 1.990547。独立求 K−λB 的第二有序特征值零点，四次与 CLI 的相对频率误差之差均小于 9.6e−14。V3 已将这一边界列入正式归档。

```sh
python lab.py study --out study-copy
cmp study-copy/measurements.csv evidence/study/measurements.csv
cmp study-copy/orders.csv evidence/study/orders.csv
python lab.py audit --out out-audit
diff -qr evidence/boundaries out-audit
python lab.py plan --family alternating --amplitude .5 --weight .5 --through-mode 8 --max-error-pct 1 --max-elements 96 --out selection-copy
diff -qr examples/selection selection-copy
python verify.py
```

1,584 条原始测量与 27 条阶估计逐字节重现。32 条跨网格检查、1,836 条两单元周期谱检查、两条病态网格拒绝记录及图均逐字节重现。周期解析与矩阵方案的最大相对频率差为 7.174261185127762e−13。示例遍历 10 个候选，N=26 最差 1.1922%，第一张小于 1% 的网格是 N=28，三份选网文件完全相同。10 项检查通过。

## 额外选网对照

另选三组几何、带宽与误差线，以手写三对角式对每个候选、每个目标模态求根，再由 CLI 正常入口测试。三次都交还第一次合格的 N。

| 网格 | 前几阶 | 容差 | 第一个合格 N | 参考带内最大误差 |
|---|---:|---:|---:|---:|
| 平滑幅度 .47 | 4 | 1% | 11 | .793866% |
| 交替幅度 −.36 | 7 | 1.7% | 20 | 1.370104% |
| 均匀 | 6 | .3% | 18 | .260850% |

```sh
python - <<'PY'
from scipy.linalg import eigvalsh_tridiagonal
from scipy.optimize import brentq
import numpy as np, subprocess, json
from pathlib import Path
for family,amp,m,tol in [('smooth',.47,4,1),('alternating',-.36,7,1.7),('uniform',0.,6,.3)]:
    def peak(n):
        t=np.arange(n+1)/n
        if family=='smooth': t=t+amp*np.sin(2*np.pi*t)/(2*np.pi)
        if family=='alternating': t[1:-1:2]+=amp/n
        h=np.diff(t)
        def root(j):
            def loc(v):
                return eigvalsh_tridiagonal(1/h[:-1]+1/h[1:]-v*5*(h[:-1]+h[1:])/12,
                    -1/h[1:-1]-v*h[1:-1]/12,select='i',select_range=(j-1,j-1))[0]
            return brentq(loc,0.,(3*j*np.pi)**2)
        return max(100*abs(np.sqrt(root(j))/(j*np.pi)-1) for j in range(1,m+1))
    pairs=[(n,peak(n)) for n in range(m+1,41) if family!='alternating' or n%2==0]
    expected=next(pair for pair in pairs if pair[1]<tol)
    d=Path('fresh-'+family)
    subprocess.run(['python','lab.py','plan','--family',family,'--amplitude',str(amp),'--weight','.5','--through-mode',str(m),'--max-error-pct',str(tol),'--max-elements','40','--out',str(d)],check=True,capture_output=True)
    result=json.loads((d/'selection.json').read_text())
    assert result['first_passing_elements']==expected[0]
    print(family,m,tol,*expected)
PY
```

**复验通过。** 平滑网格的阶数反例、离散频带边界以及选网所报的最先通过候选均有可复算证据。结果适用固定端 P1 半离散弦、所选频带及通过数值条件检查的网格。

## V4 极端长度单位复验 · 未通过

冻结提交 `015b7702cc80a990a088e11b5c7aac467adf7a88`。从该提交的 Git 对象另行提取至 `/tmp/c42-v4ind.xxeifds7`，环境同上，所有命令设 `OPENBLAS_NUM_THREADS=1`。

`python verify.py` 的 11 项测试通过。以 `python lab.py audit --out auditv4` 与 `python lab.py study --out studyv4` 重建的边界目录和原 1,584/27 条数值表与发布档一致。重跑前节独立实验，平滑网格最后一级仍为 1.990547，三种新选网条件的首个 N 仍为 11、20、18。令 c/L=2，分别以 L=10⁻²⁹⁵、1、10²⁹⁸ 测量 N=16 的全部模态及 0/.375/1 三个质量权重，三组各 45 个频率与独立均匀符号的最大相对差均低于 1.16×10⁻¹⁴。

两个可表示输出仍被正常 CLI 误拒。两条命令均返回 2 和 `frequency outside floating point range; rescale physical units`。

```sh
python lab.py spectrum --length 1e-307 --speed 20 --elements 2 --weights 0 --out physical-a
python lab.py spectrum --length 1e-306 --speed 70 --elements 4 --weights 0 --out physical-b
```

| 长度、波速、单元数 | 解析连续频率（Hz） | 集中质量离散频率（Hz） |
|---|---|---|
| 1e−307、20、2 | 1.0e308 | 9.003163161571061e307 |
| 1e−306、70、4 | 3.5e307、7.0e307、1.05e308 | 3.4107337544155144e307、6.302214213099743e307、8.234239687553641e307 |

连续频率可用 `((c/2)/L)*m` 核算，离散频率再乘 `2*sin(m*pi/(2*N))/(m*pi/N)`。两个案例的物理矩阵非零条目与所有频率均属 binary64 正常数。第一例先求 c/L 就溢出；第二例先求 (c/L)×3 再除 2 时溢出。V4 已解决共同缩放，但本次不能签认物理回执的全部声明范围。验收应同时跑通此两例并核对全部频率；真正越界或次正规输出仍应给出有理由的错误。

```sh
python - <<'PY'
import csv, subprocess, tempfile
from math import pi,sin,sqrt
for label,L,c in [('small','1e-295','2e-295'),('unit','1','2'),('large','1e298','2e298')]:
    cmd=['python','lab.py','spectrum','--length',L,'--speed',c,'--elements','16','--weights','0,.375,1','--out',label]
    subprocess.run(cmd, check=True, capture_output=True)
    errors=[]
    for r in csv.DictReader(open(label+'/spectrum.csv')):
        m=int(r['mode']); a=float(r['weight']); t=m*pi/16
        expected=m*2*sin(t/2)/t / sqrt(1-2*a*sin(t/2)**2/3)
        errors.append(abs(float(r['fem_Hz'])/expected-1))
    print(label,len(errors),max(errors))
PY
```

## V5 可表示频率与按模态输出复验 · 通过

冻结提交 `04bd91d5347b35537fcce5f34379d6a4b52f389b`，评审人 `/root/research_replication`。通过 `git ls-tree` 与 `git cat-file blob` 将冻结对象提取至新目录 `/tmp/c42-v5ind.20dnlyk8`，在该副本设置 `OPENBLAS_NUM_THREADS=1`，环境版本同 V3。

V4 的两个误拒案例均已从正常 CLI 得到频率输出。N=2、L=10⁻³⁰⁷、c=20 的集中质量第一阶为 9.003163161571061e307 Hz。N=4、L=10⁻³⁰⁶、c=70 的三阶分别为 3.410733754415515e307、6.302214213099743e307、8.23423968755364e307 Hz。连续频率用精度 90 位的 Decimal 对实际输入的 binary64 数值独立核算，离散频率再按均匀解析式核对，两例最大相对差为 2.23e−16 以下。

测试还覆盖两个方向的选择边界。N=4、L=1、c=1.7e308 时，单取第 1 阶可输出 8.28321054643768e307 Hz；按 2、1 的逆序选取并给两个质量系数，4 条结果均保持所选顺序。显式加入第 3 阶则因其连续频率越界退出 2。N=4、L=1e150、c=3e−158 时，第 1 阶处于次正规数区间而被拒，单取第 2 阶则能输出 2.700948948471318e−308 Hz。这两个真实越界请求均未留下输出目录。下列独立复验共测试八次 CLI 调用。

```sh
python - <<'PY'
import csv,subprocess,math
from pathlib import Path
from decimal import Decimal as D, localcontext
cases=[
 ('review-a','1e-307','20',2,'all','0',True),
 ('review-b','1e-306','70',4,'all','0',True),
 ('selected','1','1.7e308',4,'1','0',True),
 ('reordered','1','1.7e308',4,'2,1','0,.375',True),
 ('overflow','1','1.7e308',4,'1,3','0',False),
 ('low-valid','1e150','5.1e-158',4,'1,2','0,.375,1',True),
 ('low-invalid','1e150','3e-158',4,'1','0',False),
 ('low-only-second','1e150','3e-158',4,'2','0',True),
]
for tag,length,c,n,modes,weights,ok in cases:
    cmd=['python','lab.py','spectrum','--length',length,'--speed',c,'--elements',str(n),'--weights',weights,'--modes',modes,'--out',tag]
    proc=subprocess.run(cmd,capture_output=True,text=True)
    assert (proc.returncode==0)==ok
    if not ok:
        assert proc.returncode==2 and not Path(tag).exists()
        print(tag,'rejected:',proc.stderr.strip()); continue
    rows=list(csv.DictReader(open(tag+'/spectrum.csv'))); largest=0.
    wanted=list(range(1,n)) if modes=='all' else list(map(int,modes.split(',')))
    assert [int(r['mode']) for r in rows]==wanted*len(weights.split(','))
    for r in rows:
        j=int(r['mode']);a=float(r['weight'])
        with localcontext() as dc:
            dc.prec=90
            ex=D(float(c))*D(j)/(2*D(float(length)))
        t=j*math.pi/n;ratio=2*math.sin(t/2)/t/math.sqrt(1-2*a*math.sin(t/2)**2/3)
        largest=max(largest,abs(float(r['exact_Hz'])/float(ex)-1),abs(float(r['fem_Hz'])/(float(ex)*ratio)-1))
    assert largest<2e-13
    print(tag,len(rows),'max relative difference',largest,'last Hz',rows[-1]['fem_Hz'])
PY
```

```sh
python verify.py
python lab.py study --out formal
cmp formal/measurements.csv evidence/study/measurements.csv
cmp formal/orders.csv evidence/study/orders.csv
python lab.py audit --out boundaries
diff -qr boundaries evidence/boundaries
```

13 项测试通过。正式 1,584 个测量、27 条阶数记录、32 条网格对照、1,836 条周期谱检查、2 条拒绝记录及边界图重现。**V5 关闭了 V4 的两个高频反例，并通过仅请求可表示模态的独立复验。** 可输出范围仍要求本次需导出的频率和非零物理矩阵条目落在 binary64 正常数区间。
