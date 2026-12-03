# P02 · 最终问题与既有工作复验

独立评审 /root/literature，2026-12-03。冻结提交 `3a6dd83d337805d1ad8734632852b12f24bc6387`，项目树 `449a56e1fa04625fc03d8b62f41ecca6e566167f`。从该提交按 Git blob 提取文件，工作目录为 `/tmp/lit-b2cf-final/pps-circuit--b2cf--p02`。本评审未修改项目实现。

**结论：通过。** V1 并列验证的两个 H1 条件现已绑定于同一对顺序。主清册返回 A–B–E–D–F–C方差 50 与 A–D–F–E–C–B 方差 842，两者的零对集合不同。等规模对照也有同一对见证，比例负对照没有见证。4 组测试及全量重建通过。V2 的 CLI 零分母、范围与非整数起点子进程回归列于单元测试。

将 van Berkel–Vondenhoff 的随机顺序机制用于有限清册，对全体 720 个排列、每次四个起点的 2,880 个结果逐一计数。20 个样本质量和矩阵全部 36 个元素均与新 CLI 精确吻合。15 对单位全部能共现，最小联合概率 π_AE=1/20，混合方差 4004/15，条件期望恒为 54。该结果填补了 V1 的直接文献比较缺口。[van Berkel–Vondenhoff 原文](https://www150.statcan.gc.ca/n1/pub/12-001-x/2026001/article/00003-eng.pdf)

**剩余限制。** 同一清册将样本数改为 1 时，打乱后仍有 15 个零对，混合方差为 1470。因此 20 种样本全支持是上述清册与 n=3 的结果；程序完整枚举最多七个单位。精确门槛的登记时间证据仍与 V1 相同。

## 原命令与复算

以下命令在冻结项目目录执行。保留绝对临时路径以便重放，若更换目录，应同时替换 Python 中的路径。

```sh
python -B -m unittest -q
python -B experiment.py --out /tmp/lit-b2cf-final/pps
diff -qr output /tmp/lit-b2cf-final/pps
python -B pps.py --shuffle --json /tmp/lit-b2cf-final/ppscli.json
python -B pps.py -n 1 --shuffle --json /tmp/lit-b2cf-final/ppssingle.json
```

独立复算使用以下原命令，全部断言通过。

```sh
python -B - <<'PY'
import csv, itertools, json
from collections import Counter
from fractions import Fraction as F
from pathlib import Path
root=Path('/tmp/lit-b2cf-final')
units=list(csv.DictReader(open('samples/main.csv')))
hits=Counter()
for seq in itertools.permutations(units):
    strip=[u['id'] for u in seq for _ in range(int(u['size']))]
    for s in range(4):
        hits[tuple(sorted(strip[s::4]))]+=1
Z=sum(hits.values())
weights={u['id']:F(4*int(u['value']),int(u['size'])) for u in units}
out=json.load(open(root/'ppscli.json'))['shuffle']
assert {tuple(v['sample']):F(v['probability']) for v in out['mass']}=={s:F(h,Z) for s,h in hits.items()}
for a in weights:
    for b in weights:
        assert F(out['joint'][a][b]) == sum(F(c,Z) for s,c in hits.items() if a in s and b in s)
assert sum(F(c,Z)*(sum(weights[k] for k in s)-54)**2 for s,c in hits.items())==F(out['variance'])==F(4004,15)
r=json.load(open(root/'pps/results.json'))
for cond in ('main','equal','proportional'):
    witness=r[cond]['H1_witness']
    if witness:
        a,b=witness
        assert F(b['variance'])>=4*F(a['variance']) and F(b['variance'])>F(a['variance'])
        assert a['zero_pairs']!=b['zero_pairs']
    assert bool(witness)==(cond!='proportional')
assert len(json.load(open(root/'ppssingle.json'))['shuffle']['zero_pairs'])==15
print('2880 outcomes, 36 joint entries, 3 H1 decisions and n=1 checked')
PY
```
