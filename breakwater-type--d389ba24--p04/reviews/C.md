# P04 Breakwater Type 独立评审 C

被审版本 V1，冻结提交 `3514cfd02ef8c3b0f301d90022ed77d75adcca0b`，批次 20261201-d389ba24。评审任务 `/root/review_c`，未参与实现或修正。Linux、CPython 3.12.14。在冻结交接时复制项目至临时目录，命令从项目副本根目录执行。

阅读断行 DP 和聚合定义，实际对成对样稿运行 CLI，逐字节比对结果。

```sh
python -B -m unittest -v
python -B breakwater.py examples/before.txt examples/after.txt --width 16 > /tmp/reviewc/demo04
cmp /tmp/reviewc/demo04 evidence/demo.txt
python -B experiment.py /tmp/reviewc/p04
cmp /tmp/reviewc/p04/summary.json evidence/summary.json
cmp /tmp/reviewc/p04/trials.csv evidence/trials.csv
```

四个单测通过。样稿、2160 组 × 5 个算法的全部记录、摘要与原件一致。对 λ=16，断点总变动从 10242 降至 4696，余宽平方和从 880233 升至 906956，符合两个预设阈值。

**另一判据与反例。** 我枚举段长 1 至 5、词宽均独立选 1/2/3、列宽 3/5、所有旧断点子集、惩罚 0/16。在每一案循环全部候选新断点掩码，排除超宽行，以非末行余宽平方和加对称差独立计分，比较 optimize 的目标。18,660 次核对全部相同。对照可按以下最小版本重跑。

```python
from itertools import product
from breakwater import optimize
for n in range(1,6):
    cuts = [{j+1 for j in range(n-1) if mask>>j&1} for mask in range(1<<(n-1))]
    for ls,w,old,lam in product(product((1,2,3), repeat=n), (3,5), cuts, (0,16)):
        def cost(b):
            bounds = [0,*sorted(b),n]
            used = [sum(ls[i:j])+j-i-1 for i,j in zip(bounds,bounds[1:])]
            return (sum((w-u)**2 for u in used[:-1])+lam*len(b^old)
                    if max(used)<=w else float('inf'))
        assert cost(set(optimize(ls,w,old,lam))) == min(map(cost,cuts))
```

λ=16 允许改词前发生变化。short、seed=0、宽=32、位置=11、增长 4 的一例仍有两个上游断点改变。另有 78/2160 组词长实际上相同（收缩至下界）；当前 README 说明了保留这些行。建议 /root/p04 在分层结果旁给出数量及稳定法仍可移动上游的实际例子，便于使用“保持改词前断点”为硬条件的排版者判断。结论限于原协议的 ASCII 仿真和总量指标，主结果通过。 [逐试验结果](../evidence/trials.csv)
