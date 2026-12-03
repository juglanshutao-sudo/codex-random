# P02 独立复现与反例评审 · 第一轮

评审 C 从冻结提交 `9cc3d20bbbdddd8d12af172b06e40a76eff75e56` 的项目子树单独归档，在临时目录运行命令。本记录只评估该提交。实际运行环境为Linux 6.18.64 x86_64，Python 3.12.14，NumPy 2.3.5，SciPy 1.17.0，Matplotlib 3.10.8，Agg 后端，OPENBLAS_NUM_THREADS=1。依赖已安装。

```sh
project=residue-tach--b32bae--p02
review_dir=$(mktemp -d)
git archive --prefix="$project/" 9cc3d20bbbdddd8d12af172b06e40a76eff75e56:"$project" | tar -xf - -C "$review_dir"
cd "$review_dir/$project"
export MPLBACKEND=Agg OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export MPLCONFIGDIR="$review_dir/mpl"
```

## 重建、数值与图

```sh
python exact.py > ../exact.json
python -m unittest -v
python tach.py examples/equal.json > ../equal.json
python tach.py examples/coprime.json > ../coprime.json
python experiment.py --out reproduced
python -m json.tool reproduced/contrast.json
```

8 项自测通过。V0 精确分支数 4、2、1，三种中间读数距离 0、1/2、1/4 圈。上面三个输出 JSON 和完整重建的 rates.csv、contrast.json、trials.csv.gz、rates.png 均与对应归档逐字节相同。解压得到 5,760 条试次。

κ=12 时，4+4、2+6、3+5 各 320 次强制作答错圈率分别为 0.753125、0.528125、0.3125，拒判率为 1、1、0。4+4 减 3+5 的配对差为 0.440625，百分位区间 [0.371875, 0.50625]。κ=1 时 3+5 仍错 261/320 次；κ=120 仍错 2/320 次。实际打开重建的 1696×704 双面板图，左面板显示 3+5 在高 κ 下错圈率接近零；右面板显示 κ>0 的 3+5 拒判率为零，另两条曲线在 100% 共线。图的 SHA-256 为 `9b0089f57bd7cd8a80597cb3ae20c097ee3a80ed2d0550c8d966569ba1b73ca4`。

## 独立反例：加速多走整圈仍通过残差检查

构造连续无噪声轨迹 θ(t)=1/8+t/20+t(t−3)/40 圈。相对匀速基线 1/8+t/20，三个时刻 t=0、3、8 分别额外走 0、0、1 圈。瞬时速度从 −0.025 到 0.375 圈/刻度，一直落在实验速度窗内。真实八刻度位移为 7/5 圈、平均速度为 7/40；匀速拟合只给出 2/5 圈位移。若在第 4 刻度取第 4 次读数，两模型给出的余角分别为 17/40 和 13/40 圈，可以区分。

```sh
python - <<'PY2'
import json
from fractions import Fraction as F
t=[0,3,8]
a=[float((F(1,8)+F(s,20)+F(s*(s-3),40))%1) for s in t]
json.dump(dict(times=t,angles=a,window=[-.5,.5],kappa=120,rms_limit=.001),
          open('../accelerated.json','w'))
PY2
python tach.py ../accelerated.json
```

得到 `unique_peak`、速度 0.05、RMS=0、`within_rms_limit=true`。该结果展示了作者声明的动力学边界：即使三次余角无噪声，模型外的不同轨迹仍可能通过任何正容限。

## 可复现缺陷：半开窗上界接近真峰

```sh
python - <<'PY2'
import json
d=json.load(open('examples/coprime.json'))
d['window']=[0.02,0.049999999999995]
json.dump(d,open('../edge.json','w'))
PY2
python tach.py ../edge.json
```

上述合法输入退出码 2，输出 `measurement error: max() iterable argument is empty`。这里匀速真峰为 0.05，区间从 0.02 到略低于真峰处，似然严格递增，按接口约定应返回 `unattained_upper_limit` 并保留上界。上界改为 0.049999999999970006 后可得到预期状态。根筛选的贴边容差和端点正斜率判据之间存在空档，导致 `fit()` 在空候选上取最大值。默认仿真结果完整复现；支持任意合法半开窗的接口仍需覆盖此回归。
