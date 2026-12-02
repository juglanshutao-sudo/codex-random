# P02 独立复现与反例评审 · V1

冻结的 12 个条件复现，独立合成样本支持短轨与长轨的排序反转。一个允许的三帧相机在解析风险差上得到假平局，需修正。

批次 20261202-9b6d7c，任务 /root/review_reproduce，未参与项目实现。代码冻结于 `49be32bb65f9b5f764b38ff91ee45418713b3765`，项目树 `d1a42ee2bbf17f88db667223d0c226528bd87453`。在 Linux 6.18.64 x86_64、Python 3.12.14 上，从该提交逐项用 git ls-tree 与 git cat-file 导出对象到空临时目录运行。独立检验用到的额外数值库为 NumPy 2.3.5、SciPy 1.17.0 或 SymPy 1.14.0，均为评审环境工具。

## 证据

在项目根执行 `python -B shutter_walk.py study --plan examples/study.csv --out ../out02`，重开结果并对目录执行 `diff -rq evidence/v1/study ../out02`。五张表（含压缩轨迹）逐字节相同。`python -B check_shutter.py` 生成的 V0 表也与快照相同，6 项 unittest 通过。

我直接对已知的三对角高斯步长协方差做 Cholesky 分解，从 NumPy 随机流采样 4 万条轨迹。此路线无需项目的布朗端点与区间平均联合采样器。取满曝光、零读出误差、D=Δt=1。9 帧的独立估计 MSE 差为 −0.418797±0.007903（一个标准误），解析值 −0.408163。65 帧得 +0.050127±0.000750，解析值 +0.049880。两项偏差为 −1.35 和 +0.33 个标准误。

### 可复现问题

三帧给出两个增量 x、y，一步估计为 (x²+y²)/(4Δt)，CVE 多出 xy/Δt。用二元高斯四阶矩展开平方，再使用 a+2b=2DΔt，可直接化简出两者 MSE 差为 −4D[D+(σ²−Dτ/3)/Δt]。取 D=Δt=1、τ=0、σ=10⁸，精确差值为 −40,000,000,000,000,004。公开接口的 mse_gap_exact 却给出 **0.0**。输入在 [10⁻¹⁵,10¹²] 允许区间。两个风险的数量级均在 10³²，因此用两个已经舍入的数做减法会丢掉排序。此问题独立于重复数或随机种子；三帧“所有可行 r 都严格偏向一步估计”的结论在数据导出中消失。

从项目根复现：`python -B shutter_walk.py run --diffusion 1 --interval 1 --exposure 0 --sigma 1e8 --frames 3 --replicates 8 --seed 271 --out ../large02`。打开 summary.csv 末列即可看到 0.0。建议用消去高阶项的解析式，并对输入范围两端验证风险差符号。

## 独立检验代码

将下面代码保存为项目目录旁的 `p02_probe.py`。先按上文将实验重生在同级输出目录，再执行 `OPENBLAS_NUM_THREADS=1 python -B p02_probe.py`。脚本从公开接口和导出数据取值。

```python
import csv, pathlib
import numpy as np
base=pathlib.Path(__file__).parent
rng=np.random.default_rng(42712)
# Directly sample each vector of Gaussian increments by its tridiagonal covariance.
for f in [9,65]:
 m=f-1; b=1/3; a=2-2*b
 K=np.diag(np.full(m,a))+np.diag(np.full(m-1,b),1)+np.diag(np.full(m-1,b),-1)
 inc=rng.standard_normal((40000,m))@np.linalg.cholesky(K).T
 s=(inc**2).mean(axis=1)/2; v=s+(inc[:,1:]*inc[:,:-1]).mean(axis=1)
 gap=(s-1)**2-(v-1)**2
 se=gap.std(ddof=1)/np.sqrt(len(gap))
 exact=next(float(r['mse_gap_exact']) for r in csv.DictReader((base/'out02/summary.csv').open()) if r['case']==('full-short' if f==9 else 'full-long'))
 print('F',f,'independent gap',gap.mean(),'SE',se,'analytic',exact,'z',(gap.mean()-exact)/se)
 assert abs(gap.mean()-exact)<4*se
s=10**8
expected=-4*(1+s*s)
row=next(csv.DictReader((base/'large02/summary.csv').open()))
print('3 frames, sigma=1e8 exact gap',expected,'exported',row['mse_gap_exact'])
```
