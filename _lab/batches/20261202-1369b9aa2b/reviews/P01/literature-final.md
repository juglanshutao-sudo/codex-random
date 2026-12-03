# P01 三钟归因台 · 文献与问题终审 V3

评审人 `/root/literature`，2026-12-03，未参与项目实现。共同提交 `f63de1d90febda9e4aa52ec0cfe88c16dec4f5ae`，项目树 `f616215f963fd467781ef4cbe765b0b65be4cddb`。依据本项目 literature-v1.md 的问题，在临时副本按提交树逐文件核验 Git blob，再用 Python 3.12.14 运行。研究与本地复验在本报告范围内，整批远端交付由整合者核对。

**终审结论：在声明范围内获得支持；本职责通过。** V1 提出的参考钟选择问题已关闭。V3 用同一记录对 A 分别取 B 和 C 作直接参考，把追加比较和原登记 H1/H2 分开。注册版本及 n=96 的判断均得保留，共模不可识别及负估计仍有公开原始记录。

**独立复验。** 用 Python 3.12.14 运行研究、敏感性 CLI 及 11 项测试。主研究 CSV、JSON 以及参考敏感性 CSV、JSON 均与冻结产物逐字节相同。从 2,560 条敏感性记录单独重建 32 格的配对均值及 95% 模拟区间，并以 x=σB² 的多项式直接求解析差和实根。32 格解析差的最大绝对偏差 2.28×10⁻¹³。在默认 σB=1.7，独立组对 B/C 为 −8.59299/−0.38854，共享 A/C 组为 +69.38301/+11.28683。独立组对 B/C 的零点分别为 σB=0.264516、5.039551，共享 A/C 组对 B 的零点为 2.933413，对 C 在 [0,6] 无零点。独立组 σB=0.25 时对 B 的模拟区间跨零，单格有限模拟证据不足，解析方向仍可在假定模型下确定。

**价值及边界。** 稳定度归因对参考噪声和钟间相关敏感，是 NIST 手册与 Tavella、Premoli 已讨论的问题。项目的贡献是可重算的配对估计、反例和参考依赖的数量级。样本为同步、独立时间步的白频率噪声；相关性由已知共同驱动产生。模拟区间量化重复试验误差。实测振荡器、有色噪声或多 τ 稳定度仍待独立数据。上述边界已交代，本职责无阻塞问题。[NIST SP 1065，第 93–95 页](https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication1065.pdf) · [Tavella 与 Premoli 的会议论文摘要](https://ntrs.nasa.gov/citations/19920024130)

**复验入口。**

```sh
python -B -m unittest -q
python -B run.py examples/bench.json --json --raw /tmp/p01-main.csv > /tmp/p01-main.json
cmp /tmp/p01-main.csv evidence/trials.csv
cmp /tmp/p01-main.json evidence/report.json
python -B sensitivity.py examples/reference.json --json --raw /tmp/p01-ref.csv > /tmp/p01-ref.json
cmp /tmp/p01-ref.csv evidence/reference-trials.csv
cmp /tmp/p01-ref.json evidence/reference.json
```

<details><summary>独立核验代码（在项目目录用 python -B 执行）</summary>

```python
import json,csv,statistics as S,math,numpy as np
from numpy.polynomial import Polynomial as P
r=json.load(open('evidence/reference.json'));cfg=json.load(open('examples/bench.json'))
rows=list(csv.DictReader(open('evidence/reference-trials.csv')));mx=0
for case in r['results']:
 name=case['scenario'];a,b,c=cfg['scenarios'][name];p=P([1+(a-b)**2,1]);q=P([1+.8**2+(a-c)**2]);h=1+(a-b)*(a-c);t=1+a*a
 for ref,base in [('B',p),('C',q)]:
  D=(p*q+h*h)/95+(h-t)**2-2*(base**2)/95-(base-t)**2
  roots=[math.sqrt(x.real) for x in D.roots() if abs(x.imag)<1e-10 and 0<=x.real<=36]
  assert np.allclose(sorted(roots),case['bracketed_crossings'][ref]); print(name,ref,D(1.7**2),roots)
  for cell in case['cells']:
   if cell['reference']!=ref:continue
   bsd=cell['sigma_B'];vals=[(float(row['hat_A'])-t)**2-(float(row['baseline_A'+ref])-t)**2 for row in rows if row['scenario']==name and float(row['sigma_B'])==bsd]
   dx=S.mean(vals);half=1.96*S.stdev(vals)/len(vals)**.5;assert np.allclose([D(bsd**2),dx,dx-half,dx+half],[cell['analytic_delta'],cell['paired_delta'],*cell['ci95']]);mx=max(mx,abs(D(bsd**2)-cell['analytic_delta']))
print('rows',len(rows),'analytic_max_abs_error',mx)
```

</details>
