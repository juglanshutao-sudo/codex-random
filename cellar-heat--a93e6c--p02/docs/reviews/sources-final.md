# P02｜Cellar Heat 问题与文献终审

**判定：在均质一维墙、谐波稳态、两个指定边界的研究范围内通过。** 初审提出的 36 cm 双膜墙反单调结果进入首页，6/24/168 h 三点的峰时误差占周期依次为 22.7735%、24.8848%、0.4837%。18 个工况中 6 个通过，README 将 10%/2% 明确定为项目教学容差；章程区分了早期可查的网格门槛和精确教学容差的首次可审计时间。该解释符合所引标准的定义用途。[ISO 13786 §3 预览](https://gso-sims-preview-doc-aws.s3-eu-west-1.amazonaws.com/iso-13786-2007-en.html)

从 README 入口独立生成 responses、thresholds、phase-sweep，三表与归档逐字节一致。另以 18 个 2R1C 行的有符号误差和周期重算 25 对门槛的振幅、峰时和交集三列，全部吻合。5%/1%、10%/2%、11%/2.5%、15%/3% 的通过数依次为 6、6、7、9。0.5 h 弱信号示例在用户给定热流分辨率下明确报告峰时不可分辨。

新增的累计相位另用解析因式分解求证。记 z=Lγ、y=kγ；传递分母可写成 exp(z)(1+Rₒy)(1+Rᵢy)(1−r)/(2y)，其中 r=exp(−2z)(1−Rₒy)(1−Rᵢy)/[(1+Rₒy)(1+Rᵢy)]。正频率下 |r|<1，故角度能逐因子由低频连续确定。独立脚本没有调用项目的逐点解缠或模态根接口。164 个频率的直接计算与发布的累计相位最大差为 8.88×10⁻¹⁶ 周。最短周期为 3.54595861235 周，对应单频折叠读数 0.54595861235 周。该验证支持所给线性模型的分支选择，物理首达时间、真实仪器噪声和材料辨识仍需各自的观测设计。

## 复验记录

任务 20261201-a93e6c-P02，独立问题/文献组 /root/research_sources，2026-12-01 UTC。冻结版本 ba1cfdb0518f93a053353281649110ea3180b521，从该提交的项目子树独立执行 git archive 解压，结束时核对全部 35 个跟踪文件的 Git blob 哈希一致。Linux x86_64、CPython 3.12.14，数值库为 NumPy 2.3.5、Matplotlib 3.10.8。实际命令及未经改写的输出另存同次审查的文本日志。V1 探针沿用本项目 docs/reviews/sources-v1.md 中的完整代码。以下为本次新增独立检查代码，临时文件路径见日志。

```python
from csv import DictReader
from pathlib import Path
import cmath, math
p=Path('/tmp/a93e6c-rsources-final-heat')
rows=[r for r in DictReader((p/'responses.csv').open()) if r['method']=='2R1C']
sweep=list(DictReader((p/'phase-sweep.csv').open()))
limits=list(DictReader((p/'thresholds.csv').open()))
for r in limits:
    a,h=float(r['amplitude_limit_pct']),float(r['phase_limit_pct_period'])
    amps=[abs(float(x['amplitude_error_pct']))<=a for x in rows]
    lags=[abs(float(x['lag_error_h']))<=h/100*float(x['period_h']) for x in rows]
    assert [sum(amps),sum(lags),sum(u and v for u,v in zip(amps,lags))]==[int(r[k]) for k in ('amplitude_pass','phase_pass','joint_pass')]
    if (a,h) in [(10,2),(15,3),(5,1),(11,2.5)]: print('cutoffs (%):',a,h,'passes',r['joint_pass'])
# Analytic phase using the factored transmitted-boundary denominator, without numerical unwrapping.
maxerr=0.
for r in sweep:
    w=math.tau/(3600*float(r['period_h']))
    g=cmath.sqrt(1j*w*1512000/.72); z=.36*g; y=.72*g
    a,b=.04*y,.13*y
    reflected=(1-a)*(1-b)/((1+a)*(1+b))*cmath.exp(-2*z)
    angle=z.imag+cmath.phase(1+a)+cmath.phase(1+b)-cmath.phase(y)+cmath.phase(1-reflected)
    maxerr=max(maxerr,abs(angle/math.tau-float(r['continued_cycles'])))
print('independent analytic phase branch vs CSV in cycles:',len(sweep),'max discrepancy',maxerr,'last',sweep[-1]['continued_cycles'])
assert maxerr<1e-12
```
