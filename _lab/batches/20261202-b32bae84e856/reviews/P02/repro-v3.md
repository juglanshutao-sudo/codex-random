# P02 独立复现与反例评审 C · V3 定点记录

共同冻结提交 `205a1328ba2c4fd500931e969853110ac04c05fa`，项目 tree `7ce9a6314a75ee95141717857f8e20e7c33cc276`。逐项读取 V1 三份评审，再归档对应子树到独立临时目录。实际环境为 Linux 6.18.64 x86_64、Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8、mpmath 1.3.0，使用已安装依赖。

## 复现命令

```sh
project=residue-tach--b32bae--p02
scratch=$(mktemp -d)
git archive --prefix="$project/" 205a1328ba2c4fd500931e969853110ac04c05fa:"$project" | tar -xf - -C "$scratch"
cd "$scratch/$project"
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg
export MPLCONFIGDIR="$scratch/mpl" XDG_CACHE_HOME="$scratch/cache"
python exact.py > ../p02-exact.json
python -m unittest -v
python review_oracle.py > ../p02-oracle.json
python quadratics.py examples/hidden-acceleration.json --extra-tick 4 > ../p02-quad.json
python tach.py examples/hidden-acceleration.json > ../p02-hidden.json
python experiment.py --out reproduced
```

## 实际结果和判定

**须再修。** V1 三份反馈中的半开窗遗漏及高浓度错序均已修复。11 项自测通过。精确别名、88 位对照、隐藏加速拟合及二次分支输出与冻结文件字节相同，完整模拟的 4 个文件也相同。5,760 次测量中的主比较为 0.440625，配对区间 [0.371875,0.50625]。实绘 rates.png 的两面板分别显示强制作答错圈率与拒判率，SHA-256 前 16 位为 `9b0089f57bd7cd8a`。

旧的 C 失败输入 [0.02,0.049999999999995) 恢复 `unattained_upper_limit`。零读数谷底左侧及负速度镜像均返回合法下界，右侧报告不可达上界。κ=10¹² 的非对称对照选择 −0.12245384852314689，报告似然差 1.2454902737036657；精确反射时两可取峰并列，差为零。

另从两个**相邻**观测间隔枚举整数位移，分别求两段平均速度，再由两段中点的速度差得到加速度。这与产品从首读向两个后续时刻枚举的方程不同。原窗得到 8 条，第四读在第 4 刻度给出 8 种不同余角。改窗至 [0,0.4) 并平移时钟起点至 13，或改为 [−0.05,0.051) 并平移至 41，均精确得到 1 条。V1 隐藏加速例与匀速解仍有相同三读数、RMS=0，总位移分别为 7/5、2/5 圈。第四读只在无噪、恒加速且全程限速的这些列举轨迹中可区分。

另一评审提出的截断对称窗已独立实跑。输入 [0.05,0.075)、角 [0,0.25,0]、时刻 [0,4,8]、κ=12 时，程序报告 `unresolved_peak_order`、空 best_speeds。合向量长度为 √(1+4cos²(8πv))，在中点取谷，两端得分相等。唯一能在窗内取到最高值的速度为 0.05。镜像 [−0.075,−0.05) 同样误判。将正窗上界依次下移和上移 10⁻¹²，程序分别正确返回下界与不可达上界。待修项目是确切的截断端点等分和可达性，默认错圈率及原 V1 修订结果成立。

## 独立计算与对照输入

在上述临时项目目录继续运行，使用前面命令生成的数据。

```sh
PYTHONPATH=. python - <<'PY'
from fractions import Fraction as F
from pathlib import Path
from itertools import product
import json,subprocess
base=json.load(open('examples/hidden-acceleration.json'))
# Independent adjacent-interval, mean-velocity lift reconstruction.
for lo,hi,t0 in [('-0.5','0.5',0),('0','0.4',13),('-0.05','0.051',41)]:
 L,H=F(lo),F(hi);a,b=3,5;ys=list(map(lambda v:F(str(v)),base['angles']));oracle=set()
 for j,k in product(range(-8,9),repeat=2):
  u=(ys[1]-ys[0]+j)/a;w=(ys[2]-ys[1]+k)/b
  acc=2*(w-u)/(a+b);v0=u-acc*a/2;v8=w+acc*b/2
  if L<=min(v0,v8) and max(v0,v8)<H:oracle.add((v0,acc))
 d={**base,'times':[t0,t0+3,t0+8],'window':[float(L),float(H)]};p=Path('../p02-query.json');p.write_text(json.dumps(d))
 res=json.loads(subprocess.check_output(['python','quadratics.py',p,'--extra-tick',str(t0+4)]))
 got={(F(x['initial_speed']),F(x['acceleration'])) for x in res['branches']};extra={F(x['extra_reading']) for x in res['branches']}
 assert got==oracle and extra=={(ys[0]+4*v+8*a)%1 for v,a in oracle}
 print('quad',lo,hi,'time origin',t0,'count',len(got),'fourth readings',len(extra))
fixtures=json.load(open('examples/review-cases.json'))
for name in fixtures:
 p=Path('../p02-check.json');p.write_text(json.dumps(fixtures[name]))
 res=json.loads(subprocess.check_output(['python','tach.py',p]))
 print(name,res['status'],res['best_speeds'],res['gap_log_likelihood'])


from math import sqrt,cos,pi
for lo,hi in ((.05,.075),(.05,.074999999999),(.05,.075000000001),(-.075,-.05)):
    p.write_text(json.dumps(dict(times=[0,4,8],angles=[0,.25,0],window=[lo,hi],kappa=12)))
    z=json.loads(subprocess.check_output(['python','tach.py',p]))
    print(lo,hi,z['status'],z['best_speeds'],sqrt(1+4*cos(8*pi*lo)**2))
PY
```


### 驻峰恰在同分截断端点

同一 CLI 的两组附加输入（时刻均为 [0,4,8]，κ=12）已复验。角 [0,0,0]、窗 [0.0625,0.125) 及其镜像 [−0.125,−0.0625) 均报告 unresolved_peak_order。剖面 |1+2cos(8πv)| 的两个端点值为 1，内部仅有低谷。前窗右端恰为驻峰，后窗左端恰为驻峰；两种情况都只有可取左端达到全窗最高值。把初始角与匀速漂移叠加到先前反例，角变成 [0.1,0.75,0.9]、窗变成 [0.15,0.175)，仍同分；上界固定，将下界改为 0.149999999 或 0.150000001，程序分别返回 unique_peak 及 unattained_upper_limit。修订复验可用这些输入区分几何边界、驻点及近等分的排序。
