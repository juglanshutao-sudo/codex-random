# P02 · 独立复现、λ 敏感性与常量输入

冻结版本 `97116dd09eede742da78bb6a97c09d23a8f444c8`。评审 C，独立内部复现，2026-12-02 UTC。Linux x86_64 6.18.64，Python 3.12.14，Node v24.22.3，NumPy 2.3.5，SciPy 1.17.0，Chromium 156.0.8078.79，Playwright 1.62.0。按该 SHA 的 ls-tree 清单校验各文件 Git blob 哈希并复制到独立临时目录，所有重跑写在临时副本。下列命令从对应课题根目录运行。

## 复现

```sh
python -B -m unittest -v
python -B band_area.py --out /tmp/band-rerun
diff -rq results /tmp/band-rerun
python -B band_area.py --lambda 10000 --p .01 --seeds 12 --out /tmp/band-alt
```

5 个用例通过，默认 288 行及三份 CSV 与提交逐字节一致。对分离、重叠、边缘三种真面积单独用自适应 Gauss–Kronrod 数值积分核对，绝对差分别为 3.55×10⁻¹⁵、7.11×10⁻¹⁵、1.78×10⁻¹⁵。在非均匀边缘种子 1701 上以稀疏矩阵显式构造 D 并用通用稀疏求解器交叉验证，λ 为 10⁴、10⁵ 时与带状解的最大绝对差分别为 6.10×10⁻¹²、1.04×10⁻¹⁰ 吸光度。

## 问题与影响

1. **数值收敛的可复现缺陷。** `asls(np.full(15,.1),1e5,.01)` 对有限、合法、无峰且无噪的常量数据在 50 次后抛出 ArithmeticError。常量的二阶差分为零，原谱本身可使两个非负代价项同时为零，所以理论最优值为 0 且解唯一。以逐点权重向量精确不变作为唯一停止条件，使接近零的残差在舍入误差附近来回切换。该缺陷影响作为基线函数的通用使用，默认 288 条模拟结果不受影响。**验收**：这条输入应有限返回，最大 |z−0.1| 小于 10⁻⁸；同时保留带状/独立稀疏解对照与原模拟的量级。应避免任意截溢或静默输出未收敛解。
2. **λ 变化能反转方法排序。** 在波数不均匀的分离双峰上，原默认按点号/等波数绝对误差中位数 3.28%/0.28%。相同观测只改 λ 为 10⁴ 后为 1.596%/4.928%，排序反转。相同低 λ 下，重叠组为 9.966%/15.023%，边缘组为 67.111%/22.171%。检验说明重采样的优势随正则强度、峰位和峰形共同变化。**验收**：预设默认表照录；单列敏感性实测或将“更稳定”明确限定于已报告的网格、峰形与 λ。

## 独立探针完整源码

将以下代码保存到临时文件 `/tmp/reproduce_P02.py`，从课题根目录运行 `python -B /tmp/reproduce_P02.py`。

```python
from pathlib import Path
import sys,csv
import numpy as np
from scipy.integrate import quad
from scipy.sparse import diags
from scipy.sparse.linalg import spsolve
sys.path.insert(0,str(Path.cwd()))
import band_area as m
for n in [4,6,10,15,31,100,361]:
    for form in ['zeros','constant','ramp']:
        y={'zeros':np.zeros(n),'constant':np.ones(n)*.1,'ramp':np.linspace(.1,.2,n)}[form]
        try: z=m.asls(y,100000,.01); print(n,form,'ok',max(abs(z-y)))
        except Exception as e: print(n,form,type(e).__name__,str(e))
for name,(peaks,(lo,hi)) in m.CASES.items():
    val=quad(lambda x:sum(a*np.exp(-((x-c)/s)**2/2) for a,c,s in peaks),lo,hi,epsabs=1e-12)[0]
    print(name,'quad error',abs(val-m.gaussian_area(peaks,lo,hi)))
x=m.grid('warped')
y,_,_=m.simulate(x,m.CASES['edge'][0],1701)
n=len(x)
D=diags([np.ones(n-2),-2*np.ones(n-2),np.ones(n-2)],[0,1,2],shape=(n-2,n),format='csc')
for ly in [1e4,1e5]:
    w=np.ones(n); A=ly*(D.T@D)
    for _ in range(50):
        z=spsolve((A+diags(w)).tocsc(),w*y); new=np.where(y>z,.01,.99)
        if np.array_equal(w,new): break
        w=new
    print(ly,'independent sparse maxabs',max(abs(m.asls(y,ly,.01)-z)))
```
