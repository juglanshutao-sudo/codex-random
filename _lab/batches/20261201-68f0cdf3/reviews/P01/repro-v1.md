# P01 · 旋树迁徙 · V1 独立复现与反例

评审任务为核验同频访问次序能否在指定价格下翻转两种树的成本。评审人 `/root/audit_replication`，2026-12-01 UTC。冻结提交 `d60aa07d0f502ddff2f9eb50497c33bf5dc8bb27`，路径 `splay-migration--68f0cdf3--p01`。环境为 Linux、CPython 3.12.14。所有命令均从冻结项目目录执行，输出写入临时目录。

## 重建与独立核验

```sh
python3 -B -m unittest -q
python3 -B experiment.py /tmp/reva68_p01
for f in all-orders.csv.gz experiment.json workloads.jsonl; do
    cmp "evidence/$f" "/tmp/reva68_p01/$f" || exit 1
done
sha256sum /tmp/reva68_p01/all-orders.csv.gz
```

7 项测试通过，三份产物逐字节一致。原始压缩排列 CSV 的 SHA-256 为 `a3bb247026c964c0fc35d30dc0e935315a41762ae95220c5ae329186e78df4a8`。我用相邻键的绝对位移重算全部 34,650 条输入上的三项计数与差值，核对每条的多重集、唯一性及多项式系数给出的集合大小。固定比较数始终为 20。主价格 1 的伸展树胜、平、负为 10、20、34,620，分组和轮扫分别用 18、42 个单位。31 键主面板的固定成本为 1,032，分组 372，八个冻结洗牌为 2,542、2,414、2,498、2,522、2,550、2,524、2,508、2,460。H1、H2 均可复现。

## 压力结果与复验条件

| 单旋价格 | 胜 | 平 | 负 |
|---:|---:|---:|---:|
| 0 | 2,010 | 1,230 | 31,410 |
| 1 | 10 | 20 | 34,620 |
| 5/3 | 0 | 10 | 34,640 |
| 2 | 0 | 0 | 34,650 |

即使只收比较费，也只有 2,010 个排列严格获胜。全体轨迹至少需要 3 次旋转，因此在价格 5/3 时，最低可达成本恰为固定树的 20。再提高价格就能使所有排列落败。另一个边界是仅用相邻换键次数代理局部性。两个各换键两次的排列 `000011112222` 和 `222200001111` 的位移为 3 和 4，单位价总成本为 18 和 20。换键次数丢失了距离与初始根信息。

风险是把单位定价观察直接用于预测机器运行时间，或把手选分组当作该多重集的代表。冻结结论在声明条件内通过。若页面需报告价格稳健性，可列出 5/3 临界点和该点的平局数。修改计费、初始树或查询多重集后应重算，复验条件是此输入全量无漏项，默认价格行相同，并能在临界价格复现 10 个平局。

## 可执行的独立审查

将以下代码存为 `/tmp/review-p01.py`，在项目目录执行 `python3 -B /tmp/review-p01.py`。

```python
import csv, gzip, json
from collections import Counter, defaultdict
from fractions import Fraction
from math import factorial
seen = set()
counts = defaultdict(Counter)
switches = defaultdict(list)
with gzip.open("evidence/all-orders.csv.gz", "rt") as handle:
    for row in csv.DictReader(handle):
        word = row["order"]
        assert word not in seen and Counter(word) == {'0':4, '1':4, '2':4}
        seen.add(word)
        keys = tuple(map(int, word))
        travel = sum(abs(a-b) for a,b in zip((1,)+keys, keys))
        assert [int(row[k]) for k in ('fixed','comparisons','rotations','gap_lambda1')] == [20,12+travel,travel,2*travel-8]
        switches[sum(a!=b for a,b in zip(keys,keys[1:]))].append((travel,word))
        for price in (0,1,Fraction(5,3),2):
            diff = 12+(1+price)*travel-20
            counts[price][(diff>0)-(diff<0)] += 1
assert len(seen) == factorial(12)//factorial(4)**3
print("lambda,勝平負", [(str(k),[v[s] for s in (-1,0,1)]) for k,v in counts.items()])
print("同樣兩次換鍵",min(switches[2]),max(switches[2]))
work = [json.loads(line) for line in open('evidence/workloads.jsonl')]
print("H2 costs",[(r['mode'],r['splay_cost']) for r in work if r['size']==31])
```
