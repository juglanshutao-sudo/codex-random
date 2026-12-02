# P01 · 最终方法复验

批次 20261201-68f0cdf3。复验任务 /root/audit_method。最终冻结提交 `947b80502a154dc154debc3a09097f30351fe3ee`，原 V1 提交 `d60aa07d0f502ddff2f9eb50497c33bf5dc8bb27`。在最终冻结项目目录以 CPython 3.12.14 运行 `python -B -m unittest discover -v`，10 项通过。原独立审查脚本见 [V1 方法评审](method-v1.md)。

**M1 已关闭。** 实测整份输入校验与前缀计费配合正确。三键输入 [9] 配 --through 0 退出 2，指明第一项越界。[0,9] 配 --through 1 同样退出 2，指明第二项越界。有效 [0,1] 取前缀 0 和 1，均退出 0，accesses 分别为 0 和 1。README 解释了此语义。

**原实验。** 重新执行 V1 方法评审附录的独立程序，34,650 个唯一排列的胜、平、负仍为 10、20、34,620。30 条大树序列的三项成本全部相符。

**深化。** 通过两个新 CLI 重算归档。独立实现正向按已耗用键数的逐层动态规划，核对最终每个旋转数的精确频数、价格判定及多项式系数。4/4/4 在 λ=5/3 时 0 胜、10 平、34,640 负。16/16/16 在单位价格下共 1,355,345,464,406,015,082,330 个排列，62 种旋转次数；胜 3,083,511,235,314、平 4,466,938,830,900。该精确递推以三键闭合树形为前提。

```sh
printf '%s\n' '{"size":3,"trace":[9]}' | python -B splay.py /dev/stdin --through 0
python -B price_frontier.py 4 4 4 --price 5/3
python -B price_frontier.py 16 16 16
```

<details>
<summary>深化交叉核算脚本（在最终项目目录运行）</summary>

```python
from collections import Counter, defaultdict
from fractions import Fraction
import json, math
def forward(q, price, artifact):
    layer = {((0,0,0),1): Counter({0:1})}
    for step in range(sum(q)):
        newer = defaultdict(Counter)
        for (used,root), hist in layer.items():
            for key in range(3):
                if used[key]==q[key]: continue
                v=list(used);v[key]+=1
                out=newer[(tuple(v),key)]
                for r,m in hist.items():out[r+abs(key-root)]+=m
        layer=newer
    h=Counter()
    for v in layer.values():h.update(v)
    tot=math.factorial(sum(q))//math.prod(math.factorial(v) for v in q)
    assert sum(h.values())==tot
    d=json.load(open(artifact)); assert h=={t['rotations']:t['orders'] for t in d['histogram']}
    outcome=Counter()
    for r,m in h.items():
        gap=sum(q)+(1+price)*r-(2*q[0]+q[1]+2*q[2])
        outcome['loss' if gap>0 else 'win' if gap<0 else 'tie']+=m
    assert all(outcome[k]==v for k,v in d['verdicts'].items())
    print(q,tot,dict(outcome),len(h))
forward((4,4,4),Fraction(5,3),'evidence/threshold.json')
forward((16,16,16),Fraction(1),'evidence/price-16.json')
```

</details>
