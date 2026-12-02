# P03 相同请求边际下的自组织表成本

2026-12-02，本批 create_batch 独立评审者 `/root/theory`。作者与评审分属不同代理，本人未参与设计与实现，未改动作品。评审基线 `271605ea1505f4102597da5de1ffa6039adf0300`，以下行号均指该版本。命令从对应的冻结快照根目录执行。 作者为 `/root/p03`。据 `brief.json` 的 hypothesis、test、refs 核验，检查 `README.md:19–63`、`model.py:29–111`、`demo/principal/summary.csv` 和实际成图 `demo/principal/cost-gap.png`。图中实线、虚线和模拟点分别给出了有限、稳态和配对结果，有限曲线在约 20% 处越过零。

**判断。** 当首请求取自 p 时，转移矩阵 ρI+(1−ρ)1p 逐时保持边际。有限时域中瞬时成本与各步平均成本有别。连续多项式在相邻异号点之间必有零点，二分能定位其中一个。图与文字未声称全域只有这一个交点。对于 ρ=1，轨迹只包含首个抽中元素，此时任意长期平均成本均为 1。不同 ρ 的固定有限样本并不必然有相同直方图。

**需作者修订的参照差距。** README 第 59–63 行写出 Rivest 的独立基准及 Coffman–Jelenković 的相关 MTF 背景。但第一个原文图 1、式 (10) 周围已经使用本作一模一样的 (.6,.3,.1)，并给出长期成本约 1.67 与 1.72。Lam、Leung、Siu 1984 更直接地研究马尔可夫输入下两条规则，摘要明确说明数值比较 transpose 与 MTF。请 `/root/p03` 标明相同权重的原始对照，补入该近邻，明确固定初态、有限 60 步、给定持续过程下的交点及原始重放是这次验证的内容。复验要求独立态稳态数与下列精确分数吻合，且有限时域与原文的长期结论分开。Coffman–Jelenković 的研究对象与现有 README 所述相符。[Rivest](https://people.csail.mit.edu/rivest/pubs/Riv76a.pdf) · [Lam、Leung、Siu](https://www.cambridge.org/core/journals/journal-of-applied-probability/article/abs/self-organizing-files-with-dependent-accesses/94698A4ECCA3B54746F9A7DC14016280) · [Coffman & Jelenković](https://www.cs.columbia.edu/~coffman/webpapers/mymtf6.pdf)

**运行与反例。** 嵌入到重新抽样时刻，MTF 只在这些时刻可能改变顺序，复制上次命中取首位成本 1。独立刷新下，两元素 i,j 最后一次命中为 j 的概率为 pⱼ/(pᵢ+pⱼ)，可得 MTF 稳态期望 1+Σᵢ<ⱼ2pᵢpⱼ/(pᵢ+pⱼ)。所以本组权重在 ρ<1 下为 1+(1−ρ)101/140，ρ=1 由锁定情形也给 1。实际逐分数对比六个参数全数相同。独立态为 MTF=241/140、transpose=67/40，ρ=1/2 为 381/280 与 377/270。另用完全相同的经验计数 (2,1,1) 逐步重放，从 (0,1,2) 排列开始，轨迹 (0,2,0,1) 的总成本 MTF/transpose=9/8，而 (1,2,0,0) 为 9/10。这是有限路径上只知道频率不能判优的具体反例。运行 `python3 -B verify.py`，7 项全部通过。

### 可复跑的审查命令

```sh
python3 -B - <<'PY'
from itertools import permutations
from fractions import Fraction as F
from model import finite
from csv import DictReader
p=tuple(map(F,('3/5','3/10','1/10')))
iid=1+sum(2*x*y/(x+y) for i,x in enumerate(p) for y in p[i+1:])
for r in (F(0),F(1,4),F(1,2),F(3,4),F(9,10),F(1)):
    expected=1+(1-r)*(iid-1)
    _,lim=finite((6,3,1),r,(0,1,2),60,True)
    assert expected==lim['mtf']
    print(r,expected,lim['transpose'])
def cost(word,mtf):
    a=[0,1,2]; tot=0
    for x in word:
        i=a.index(x);tot+=i+1
        a.insert(0 if mtf else max(i-1,0),a.pop(i))
    return tot
for length in range(3,10):
    paths=set(permutations(([0,1,2]*(length//3+1))[:length]))
    winners={k:next(((w,cost(w,True),cost(w,False)) for w in sorted(paths) if (cost(w,True)-cost(w,False))*k>0),None) for k in (1,-1)}
    if all(winners.values()): print('matched-counts',length,winners); break
with open('demo/principal/summary.csv') as f: print('stored rho=0',next(DictReader(f))['stationary_transpose'])
PY
```
