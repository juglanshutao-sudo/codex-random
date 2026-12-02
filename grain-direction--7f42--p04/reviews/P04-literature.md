# P04 · 方向分层、总体风险及反例复核

**结论：通过。** 按预设的均匀方向误差半宽，在四个分割/预算下，总体差值的已观察到的过零点均大于 45°。固定误差角与半宽有显著不同的答案。

独立任务 `/root/review_literature/P04`，冻结提交 `9580ca95ecbbea14958a8a00cf356567782d260e`。在 `/tmp/preflight-lit-9580/grain-direction--7f42--p04` 副本检查。Linux x86_64、Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0。

## 文献与假设

Singh 与 Jarosz 已证明采样谱和被积分对象频谱的方向匹配会改变积分方差，并直接讨论各向异性。项目将问题收敛为两个小预算、矩形规则分层、正弦纹理及指定方向误差分布，可视为一个有限预算的量化例子。Christensen 等评估渐进多重抖动和 scrambled Sobol；当前只包括其相关的有限点数对照。Heck 等分析蓝噪声频谱振荡引起的混叠，本文没有实现其蓝噪声构造，也未评价视觉质量。这些差距陈述与三份来源一致。[各向异性采样谱](https://cs.dartmouth.edu/~wjarosz/publications/singh17convergence.html) · [渐进多重抖动](https://research.pixar.com/docs/2018.Others.CKK.pdf) · [受控混叠](https://graphics.uni-konstanz.de/publikationen/Heck2013BlueNoiseSampling/index.html)

## 数据与反例

直接用协议中的谐波阶数、振幅，依次对 25,600 行重新计算 `0.5+sum(A*sin(phase)*sinc(h*f*cos(theta))*sinc(h*f*sin(theta)))`。与原始 CSV 真值最大绝对差为 1.11e−16。逐行计算矩形平方误差减去正方平方误差，45° 半宽设计集在 16、64 点的算术均值分别为 −0.00041146、−0.00003719；留出集分别为 +0.00010012、−0.00007758。留出 16 点的样本符号翻转不足以在置信带中确定反转，符合原文。

独立命令 `python3 /tmp/preflight-lit-9580/research_controls.py grain`。利用等面积格样本在给定相位下条件独立，平均每格真值方差得到 MSE = Σ A²(1−T²)/(2N)，其中 T 是格内两个方向的 sinc 乘积。独立相位消去跨谐波项。重新用 72 点 Gauss–Legendre 而非项目所用自适应积分，对 [0,w] 积分所得根依次为设计 63.1325802°、51.7909097°，留出 60.3352705°、52.5527287°。均匀角度分布和离散频率的等权不可省略。独立固定角度反例在四个配方上均有 26.565051° 的零点：当 tanθ=1/2 时，矩形格的两个 sinc 自变量恰是正方格的两个自变量互换。在固定 45° 时四个差值均为正；在均匀 ±45° 时四个总体积分均为负。直接把半宽解释成单个纹理允许的偏角会反转推荐，README 已明确区分。

随机敏感性仅对预设网格使用同时带，理论数值只在相邻异号区间内定位一根，不能证明域内唯一性。适用范围为相对像素轴矩形、独立抖动和均匀相位；没有推断一般图像或人眼效果。

## 可移植复算脚本

把以下代码另存为 review.py，执行 `python3 review.py /path/to/project-copy`。

```python
import csv, gzip, json, math, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
from scipy.optimize import brentq, minimize_scalar

def p(_):
    return Path(sys.argv[1])

def load(path):
    with (gzip.open(path,'rt') if path.name.endswith('gz') else path.open()) as f: return list(csv.DictReader(f))

def grain():
    c=json.loads((p(4)/'protocol.json').read_text())
    u,w=np.polynomial.legendre.leggauss(72); u=(u+1)/2;w/=2
    for name in ['design','holdout']:
        for n in [16,64]:
            s=int(n**.5)
            def delta(width,personal=False):
                theta=(np.array([1]) if personal else u)*math.radians(width)
                fac=[]
                for f in c[name+'_frequencies']:
                    var=0
                    for h,amp in c[name+'_harmonics']:
                        x=h*f*np.cos(theta);y=h*f*np.sin(theta)
                        var+=amp**2/(2*n)*((np.sinc(x/s)*np.sinc(y/s))**2-(np.sinc(x/(2*s))*np.sinc(y/(s/2)))**2)
                    fac.append(var)
                v=np.mean(fac,0)
                return v[0] if personal else w@v
            print(name,n,'uniform-halfwidth root',brentq(delta,45,90),'fixed-error first root',brentq(lambda t:delta(t,True),0,45),'D0,D45(uniform),D45(fixed),D90',delta(0),delta(45),delta(45,True),delta(90))
    rows=load(p(4)/'results/trials.csv.gz');print('raw rows',len(rows),list(rows[0]))

grain()
```
