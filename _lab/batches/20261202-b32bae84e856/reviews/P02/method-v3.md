# P02 独立方法评审 B｜转角编码器的加速度反例与截断窗

**审查对象**　V3 提交 `205a1328ba2c4fd500931e969853110ac04c05fa`，项目树 `7ce9a6314a75ee95141717857f8e20e7c33cc276`。评审基于独立临时目录中的归档，未改动产品源码。V1 原问题见同目录 `method-v1.md`。

**需修订。** V1 的单调窄窗问题已经关闭，恒加速度反例和主实验正确。另一个有解析解的边界情况仍会拒绝报告可以达到的唯一最佳速度。

测试运行 11 项全部通过。重新计算的 5760 行试次（gzip）、汇总、对比和图共 4 份输出全部与 evidence/ 逐字节一致。从真速度与强制/基线估计独立重算，κ=12 时 4+4、2+6、3+5 三组各 320 次，强制错答数分别为 241、169、100，最近弧基线为 251、270、259。三种节拍共用试次和速度窗，主对比 0.440625，配对 95% 区间 [0.371875,0.50625]。

原 V1 谷底右侧的极窄窗口正确返回 unattained_upper_limit。左侧及负速度镜像均返回下界唯一峰。高集中度的独立峰例返回唯一负速度 −0.12245384852314689 和间隙 1.2454902737036657；精确镜像内部峰例返回两个可取峰及间隙 0。新模型另用分数拉格朗日多项式 θ(t)=1/8+At²+Bt 完整枚举，在 t=3、8 添加整数圈后核对两端瞬时速度满足窗口。严格的半开速度范围限定 8 刻度间位移绝对值不超过 4 圈，枚举两点各 −8…8 圈已覆盖所有可能。独立集合与 CLI 的八条轨迹逐项相同，匀速轨迹恰为 1 条。对原三刻度重复预报只会得到 1/8、11/40、21/40；第 4 刻度有八个不同预报，包含匀速的 13/40 与所举加速轨迹的 17/40。此判定限于精确读数及恒加速度模型。

**新增失败复验。** 来源评审提出下列案例，本评审在独立归档运行并给出闭式校核。

```sh
cat > symmetric.json <<'JSON'
{"times":[0,4,8],"angles":[0,0.25,0],"window":[0.05,0.075],"kappa":12}
JSON
python -B tach.py symmetric.json
```

CLI 返回 `status=unresolved_peak_order`、`best_speeds=[]`，两个端点的相对对数似然十进制字符串均为 `14.1068460550193551000489429113377464463436585`。提取共相因子后有 |S(v)|²=1+4cos²(8πv)。两个端点的和为 1/8，关于谷底 v=1/16 对称，目标在内部严格低于端点。左端 0.05 包含、右端 0.075 排除，故唯一可取全局最大值为 0.05。修后应报告 unique_peak、best_speeds=[0.05]，并继续标识上界为排除端点；真值等同与微小非零扰动应区别处理。

## 隔离复验命令

在仓库根目录执行后进入项目临时目录。Python 3.12.14。

```sh
rev=205a1328ba2c4fd500931e969853110ac04c05fa
git rev-parse "$rev:residue-tach--b32bae--p02"
review_tmp=$(mktemp -d)
git archive "$rev:residue-tach--b32bae--p02" | tar -x -C "$review_tmp"
cd "$review_tmp"
python -B -m unittest -v
python -B experiment.py --out fresh
python -B quadratics.py examples/hidden-acceleration.json --extra-tick 4 > branches.json
```

## 独立探针

在同一临时目录执行，使用公开入口和归档原始数据。

```sh
python -B - <<'PY'
import csv, gzip, json, subprocess, sys
from pathlib import Path
from fractions import Fraction as F
from itertools import product
for name,c in json.loads(Path('examples/review-cases.json').read_text()).items():
    Path('own.json').write_text(json.dumps(c))
    d=json.loads(subprocess.check_output([sys.executable,'tach.py','own.json']))
    print(name,d['status'],d['best_speeds'],d['gap_log_likelihood'])
expected=set()
for m,n in product(range(-8,9), repeat=2):
    u3=F(3,20)+m; u8=F(2,5)+n
    # Lagrange through t=0,3,8. Differentiate polynomials at 0 and 8.
    A=(u8-8*u3/3)/40; B=u3/3-3*A
    if min(B,B+16*A)>=-F(1,2) and max(B,B+16*A)<F(1,2):
        pred=(F(1,8)+16*A+4*B)%1
        expected.add((B,2*A,pred))
doc=json.loads(subprocess.check_output([sys.executable,'quadratics.py','examples/hidden-acceleration.json','--extra-tick','4']))
found={(F(b['initial_speed']),F(b['acceleration']),F(b['extra_reading'])) for b in doc['branches']}
assert expected==found
print('exact',len(found),'constant',sum(a==0 for _,a,_ in found),'unique fourth',len({p for _,_,p in found}),sorted(str(p) for _,_,p in found))
for tick in [0,3,8]:
    c=json.loads(subprocess.check_output([sys.executable,'quadratics.py','examples/hidden-acceleration.json','--extra-tick',str(tick)]))
    print('observed tick',tick,{b['extra_reading'] for b in c['branches']})
rows=list(csv.DictReader(gzip.open('evidence/trials.csv.gz','rt')))
for s in ['4+4','2+6','3+5']:
    subset=[r for r in rows if r['schedule']==s and r['kappa']=='12']
    print(s,len(subset),sum(abs(float(r['speed'])-float(r['forced']))>=1/16 for r in subset),sum(abs(float(r['speed'])-float(r['baseline']))>=1/16 for r in subset))
PY
```
