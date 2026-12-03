# P02 · 仿射收敛与镜像扫描通过复验

独立内部评审 C，2026-12-03 UTC。冻结提交 `a85a4303a732997a87ec83274b98c4311bfe7030`。根据 git ls-tree 所列 blob 哈希核实复制了限定目录的 93 份文件。生成、拍摄及比较均在临时副本进行。Linux x86_64 6.18.64，Python 3.12.14，Node v24.22.3，NumPy 2.3.5，SciPy 1.17.0，Chromium 156.0.8078.79，Playwright 1.62.0。

**判定：通过所述模拟研究及 V1 修复验收。** 近乎仿射的极低振幅输入仍可能触发显式收敛异常，范围详见下文。

## 实际运行

```sh
python -B -m unittest -v
python -B band_area.py --out ../../band && diff -rq results ../../band
python -B band_area.py --lambda 10000 --p .01 --seeds 12 --out ../../band-low
python -B sensitivity.py --out ../../spectra && diff -rq sensitivity ../../spectra
python -B ../../p02-extra.py
```

9 项单元测试通过；V1 原始 288 行与全部三个 CSV、V3 的 27 种设置及四个 CSV 全部字节相同。重跑初审 P02 末尾脚本中的常量、线性、零值面板（长度 4 至 361），21 个解均与输入逐点相等。原 15 点的常量 0.1 现准确返回。对默认模拟，自适应积分与真面积最大相差 7.11×10⁻¹⁵，独立稀疏求解器与带状解在 λ 为 10⁴、10⁵ 的边缘谱最大分别相差 6.10×10⁻¹²、1.04×10⁻¹⁰。12 个 V1 种子在 λ=10⁴ 的左密分离峰误差复得 1.596%/4.928%，验证此前反例。

## V3 结果与数值边界

从三个逐次面积 CSV 独立重算 1,728 条观测配对、27 组中位绝对误差、组内配对差与胜场。以归档数值精度复核，每个统计量差均小于 10⁻⁶ 个百分点，胜负计数完全相等。逐点镜像恒等式 `warped[::-1]+mirrored=2600` 的最大偏差为零。边缘峰 λ=10⁵，左密的按点号/等波数误差为 47.2465%/12.7111%，等波数 64/64 胜；相同峰、参数改右密后为 12.4691%/13.0272%，等波数 0/64 胜。左密分离峰 λ=10⁴/10⁵ 的等波数胜场分别为 0/64 与 63/64。

额外的有效输入 `0.1+1e-10*sin(linspace(0,2π,15))` 在 λ=10⁵、p=.01 时仍达到 50 次迭代上限。其起伏幅度远低于本文模拟的 0.003 吸光度噪声，也落在新加的数值仿射特判之外。不能从这次常量修复推论任意近仿射输入均收敛。输出保留了显式错误，原研究及 V3 汇总均未受此例影响。

## 独立 V3 复核脚本

保存为临时脚本，从项目根目录用 `python -B /tmp/probe.py` 运行。

```python
import csv,sys,statistics
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path.cwd()))
from band_area import grid,asls
ref=Path('sensitivity')
reports=list(csv.DictReader((ref/'summary.csv').open()))
count=0
for g in reports:
    r=[x for x in csv.DictReader((ref/(g['case']+'.csv')).open()) if x['grid']==g['grid'] and x['lambda_']==g['lambda_']]
    assert sorted([int(x['seed']) for x in r])==list(range(5001,5065))
    ei,eu,ed=[],[],[]
    for row in r:
        t=float(row['truth'])
        i=100*abs(float(row['index_area'])-t)/t;u=100*abs(float(row['uniform_area'])-t)/t
        ei.append(i);eu.append(u);ed.append(i-u)
    assert all(abs(statistics.median(z)-float(g[k]))<1e-6 for z,k in [(ei,'median_abs_index_pct'),(eu,'median_abs_uniform_pct'),(ed,'median_paired_delta_pp')])
    assert sum(v>1e-6 for v in ed)==int(g['uniform_wins'])
    assert sum(v< -1e-6 for v in ed)==int(g['index_wins']);count+=len(r)
    if g['case']=='edge' and g['lambda_']=='100000':print(g['grid'],g['uniform_wins'],g['median_abs_index_pct'],g['median_abs_uniform_pct'])
print('rows',count,'reflection max discrepancy',max(abs(grid('warped')[::-1]+grid('mirrored')-2600)))
for n,amp in [(15,1e-10),(51,1e-12),(15,1e-14)]:
    y=.1+amp*np.sin(np.linspace(0,2*np.pi,n))
    try: asls(y,1e5,.01); print(n,amp,'converged')
    except ArithmeticError: print(n,amp,'iteration cap')
```
