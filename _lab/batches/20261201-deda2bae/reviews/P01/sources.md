# P01 问题、文献与边界独立审查

评审任务 `/root/science_sources`（独立评审甲），2026-12-01 UTC。未参与本批产品编写或修改。核对说明书 §9.3 的问题与已有工作责任、项目登记与 README、实现、原始表和相应版本 diff。提交 `bca22cd49d17c11ac9da0f1b8fe5354dbeb9eee3`，项目树 `95bbe99672d86b2d1fc66d5aab94d573cce5d5c3`，阶段 V1。环境 Linux x86_64、Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0。

**判断：通过本责任范围。** H1–H3 的确定性结论成立于精确时刻、标量瞬时值、已知独立量程与 Lipschitz 上界。固定种子的覆盖与中位误差只描述本实验。识别区间可达性由凸组合和跨段拼接保证，样本支持另有逐行数值复核。实验不识别实际设备的真实 L，也没有测试测量噪声。

**资料核对。** Tiger Data 明确给出 LOCF 与梯形两类填补。SciPy 的 PCHIP 接口对插值多项式给出定积分，文档描述异号割线的导数规则。trapezoid 按输入顺序使用时刻。Alvarado 等第 2 页式 (4)–(5) 支持标量上下极端延拓。量程裁剪后仍通过端点，分段可达积分下界和上界均可逐段相加。[Tiger Data](https://www.tigerdata.com/docs/reference/toolkit/time_weight/time_weight) · [SciPy PCHIP](https://docs.scipy.org/doc/scipy/reference/generated/scipy.interpolate.PchipInterpolator.html) · [SciPy trapezoid](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.trapezoid.html) · [Alvarado、Mitrea、Mitrea](https://rjalvarado.people.amherst.edu/publications/whitney.pdf#page=2)

**可执行意见。** Melnik 与 Melnik 在式 (1.8)–(1.11) 已给出由约束类的可达上下包络之中点作最优恢复和积分的原则。建议在后续补注引用它，把本项目的贡献具体落到带量程的时序、解析逐段账本和开放实验。此补注不改变 V1 预注册。[作者论文](https://m3ai.wlu.ca/research/publications/EJ-43.pdf#page=4)

**独立计数。** 对照登记的三个信号族、32 种子、2 个抖动、3 个删除水平。沿用登记的信号与时刻生成器，从每段梯形面积出发加减帐篷面积，再扣除截头三角形。该公式独立于产品的折线顶点积分。误差上限与文件中 576 个样本全部相符。裁剪等级还解释了本样本的 203 个平手；一般情况下上下裁剪的面积也可能恰好抵消。

## 独立核对命令

在快照目录执行下列命令。研究证据来自本版本内的原始表。

```sh
cd /workspace/intake-deda/snapshots/P01/bca22cd49d17/slewbound-quadrature--deda--p01
python -B - <<'PY'
import csv
from collections import Counter
from itertools import pairwise
from experiment import trajectory, schedule

clipping = Counter()
residual = 0
coverage = 0
for r in csv.DictReader(open('evidence/runs.csv')):
    seed, jitter, drop = int(r['seed']), float(r['jitter']), int(r['removed'])
    f, truth = trajectory(r['family'], seed)
    all_t, start = schedule(seed, jitter)
    t = [u for i,u in enumerate(all_t) if not start <= i < start + drop]
    lo = hi = 0.
    upper = lower = False
    for a,b in pairwise(t):
        y,z,h = f(a),f(b),b-a
        trapezoid = h*(y+z)/2
        bulge = (h*h-(z-y)**2)/4
        p,v = (y+z+h)/2,(y+z-h)/2
        upper |= p>4
        lower |= v<0
        hi += trapezoid+bulge-max(0,p-4)**2
        lo += trapezoid-bulge+max(0,-v)**2
    residual = max(residual, abs(lo-float(r['lower'])), abs(hi-float(r['upper'])))
    coverage += lo-9.6e-9 <= truth <= hi+9.6e-9
    clipping[upper, lower] += 1
print('covered',coverage,'max_abs_disagreement',residual,'clipping',clipping)
PY
```

实际输出如下。

```text
covered 576 max_abs_disagreement 4.263256414560601e-14 clipping Counter({(False, False): 203, (True, True): 192, (True, False): 158, (False, True): 23})
```
