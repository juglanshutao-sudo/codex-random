# 闪射时钟联合拟合 · V3 独立终验

独立复现评审人 `/root/repro_review`，批次 `20261202-f706594b80d9`。以下命令在冻结 V3 的临时副本中执行。环境为 Linux x86_64，CPython 3.12.14，数值与绘图工具分别为 NumPy 2.3.5、SciPy 1.17.0 和 Matplotlib 3.10.8。

```sh
dir=flash-half-rise--f706594b80d9--p02
mkdir -p "/tmp/f706-repro-final/$dir"
git archive "83fd7230ddd92b5ac7470ef77487344db61853bf:$dir" | tar -xf - -C "/tmp/f706-repro-final/$dir"
cd "/tmp/f706-repro-final/$dir"
export OPENBLAS_NUM_THREADS=1 MPLCONFIGDIR=/tmp/f706-review-mpl XDG_CACHE_HOME=/tmp/f706-review-cache
```

## 初审反例复验

原采样间隔 8.328208205205129×10⁻⁶ 秒会生成 20002 点。新版在分配前拒绝该输入，另测 20001 点亦拒绝，19999 点通过。自动边界例中，dt=t*/1600、脉宽=798.5dt 正好生成 20000 点。零点前首次过半后再次穿越的测试亦通过。

## 实验和样例重建

```sh
python flash.py --out replay-demo
python study.py --out replay
cmp replay/trials.csv evidence/trials.csv
python joint_study.py --out replay-joint
diff -qr evidence/joint replay-joint
python flash.py --fit-clock --offset -.0016656 --seed 0 --out unknown-clock
cmp unknown-clock/curve.csv example/unknown-clock/curve.csv
cmp unknown-clock/estimates.json example/unknown-clock/estimates.json
python -B -m unittest -q
```
V1 原始估计、V3 的 1088 条配对记录、34 个条件汇总、162 个剖面点及 PNG 均逐字节复现。未知时钟样例的联合估计为 9.98894706 mm²/s，时移 −0.0017065992 s。10 项单测通过。

从逐条表重新取绝对误差 p95，16 个早/晚触发组全部满足联合小于固定，固定在 9.9415%–12.7586%，联合在 1.1194%–2.2750%。稀疏长脉冲组 21 个 weak、11 个 unresolved，仅有值的 21 个在 p95 处为 147.5895%。该条件种子 0 的独立剖面表中 5.4687–50 mm²/s 共 56 个点均位于最低均方残差的 1.1 倍内。

另用保留种子 80、99，把偏移扩大到 ±0.6t*，脉宽 0.5t*，每 0.1t* 采样。联合法四个估计 9.9411、9.9514、10.0675、10.0065 mm²/s，固定模型依次为 21.1217、6.4457、21.2888、6.4752。稀疏且脉宽 12t* 时，种子 80 联合解仅 2.8133，标记 weak，种子 99 因到达边界无解。**接受**。原长度缺陷已关闭，复现支持论文在既定条件内的判断及不可分辨边界。

```sh
python - <<'PY'
import math
from flash import record
from inverse import FO_HALF,estimates
from joint import fit_clock
u=FO_HALF/10
for denom in [19998,19998.5,19999.5]:
    sample=u*12/denom
    n=math.ceil(2*u/sample)+math.ceil(10*u/sample)+1
    try: print('sample cap',denom,n,len(record(1,10,0,sample,0,0,173)[0]))
    except ValueError as e: print('sample cap',denom,n,str(e))
for seed in [80,99]:
    for w,samp,offset,noise in [(.5,.1,-.6,.005),(.5,.1,.6,.005),(12,1,.6,.04)]:
        t,c,y=record(1,10,w*u,samp*u,offset*u,noise,seed)
        fixed=estimates(t,y,1,w*u)['box_fit']; j=fit_clock(t,y,1,w*u,fixed)
        print(seed,w,samp,offset,round(fixed,4),j['alpha_mm2_s'],j['status'],j['reason'],j['offset_s']/u if j['offset_s'] is not None else None)
PY
```
