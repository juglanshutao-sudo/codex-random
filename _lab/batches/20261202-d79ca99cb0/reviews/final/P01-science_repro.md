# P01 · 成本预算与计划选择通过复验

独立内部评审 C，2026-12-03 UTC。冻结提交 `a85a4303a732997a87ec83274b98c4311bfe7030`。根据 git ls-tree 所列 blob 哈希核实复制了限定目录的 93 份文件。生成、拍摄及比较均在临时副本进行。Linux x86_64 6.18.64，Python 3.12.14，Node v24.22.3，NumPy 2.3.5，SciPy 1.17.0，Chromium 156.0.8078.79，Playwright 1.62.0。

**判定：通过。** V1 固定分配和 V3 总预算的预报、实测已分别核对。两套指标均以逻辑槽与重算正弦项计数。

## 实际运行

从冻结临时副本项目目录运行，`../../` 为仅供本次复现使用的输出目录。

```sh
node evidence/v0.cjs > ../../v0.json && cmp evidence/v0.json ../../v0.json
node verify.cjs > ../../v1.json && cmp evidence/v1.json ../../v1.json
node verify-budget.cjs > ../../v3.json && cmp evidence/v3.json ../../v3.json
python evidence/capture.py
python -B ../../p01-extra.py
```

复用了初审 P01 末尾的独立精确枚举脚本，固定新种子 417821，链长最高 12，成本在 1–128 之间。3,592 个固定 K/W 问题的 309,760 个分区全部与执行器以及 DP 最小值一致。全部 V0/V1/V3 JSON 逐字节相同。浏览器实际跑过分配行加载、零重算、首末窗、键盘、手机布局和最低实测提示。

## V3 结果与反例

- 全部 48 组共 312 个预算配置以独立的逐边权重公式重算，预测成本与实际成本均逐行吻合。准确预测时，总预算 8 的周期尖峰以 5+3 得 293（4+4 为 312）；连续热区以 4+4 得 416（5+3 为 429）。
- 预测错移 8 时，尖峰的 5+3 预报 310、实测 565；4+4 预报 313、实测 478。两者采用各自从同一预测生成的切点。最小预报与事后实测最小在这里分离，作者的文义已限定于提交的候选集。
- 仅末级成本 128，独立穷举所有 39,711 个四段分区得最小 144，有 35 个并列解。重放系数对每段末级恒为零，因而末端成本再高也不会产生额外重放。V1 预设的 15% 两情境联合要求仍失败。

## 独立 V3 复核脚本

保存为临时脚本，从项目根目录用 `python -B /tmp/probe.py` 运行。

```python
from pathlib import Path
from itertools import combinations
import json
r=json.loads(Path('evidence/v3.json').read_text())
def score(c,s,w):
    return sum(c[i]*((b-1-i+w-1)//w)
               for a,b in zip(s,s[1:]+[len(c)]) for i in range(a,b))
nalloc=0
for g in r['budgets']:
    mode=g['profile']; weights=[(16 if 16<=i<32 else 1) if mode=='cluster' else (16 if i%9==2 else 1) if mode=='spikes' else (128 if i==63 else 1) if mode=='terminal' else 1 for i in range(64)]
    f=[weights[(i-g['shift'])%64] for i in range(64)]
    for x in g['rows']:
        assert x['expected']==score(f,x['starts'],x['w'])
        assert x['observed']==score(weights,x['starts'],x['w'])
        assert x['peak']<=g['budget'];nalloc+=1
    if g['budget']==8 and mode=='spikes' and g['shift']==8:
        print('shift',[(x['k'],x['expected'],x['observed']) for x in g['rows']])
scores=[score([1]*63+[128],[0,*s],4) for s in combinations(range(1,64),3)]
print(nalloc,len(scores),min(scores),scores.count(min(scores)))
```
