# P04 汇总边际对总体组率差的识别

2026-12-02，本批 create_batch 独立评审者 `/root/theory`。作者与评审分属不同代理，本人未参与设计与实现，未改动作品。评审基线 `271605ea1505f4102597da5de1ffa6039adf0300`，以下行号均指该版本。命令从对应的冻结快照根目录执行。 作者为 `/root/p04`。据 `brief.json` 的 hypothesis、test、refs，检查 `README.md:20–56,72–78`、`margin_witness.py:85–134`、`examples/release.csv`、`examples/release_map.csv`、`evidence/census.csv` 和完整 `evidence/census-cases.csv.gz` 的记录数。

**判断。** 两组互补、参与二值且各区互斥，在每区固定三个精确整数边际时，各可行 xᵢ 均是连续的一段整数。区之间没有额外耦合，所以总 X 的可达值覆盖两端之间的每一个整数；变换后的组率差以格距 N/(AB) 变化，可达符号须按格点判断。合并保留组率分母 A、B，用旧见证的逐格汇总即可证明可行集嵌套。等区权的生态回归且含截距，这一描述与实现一致。理论与文献责任通过，未发现必须修复的数学或参照问题。

**文献与适用边界。** Imai、Lu、Strauss 的 eco 手册明确归功于 Duncan–Davis (1953) 并实现该界。Cambridge 章节作者提出保证可行的回归法，与作品比较的无约束 OLS 各有明确假设。Jiang 等是在额外的线性情境效应条件下缩窄 Duncan–Davis 界，作品据实限定为只用边际。总体由全体已计数个人组成，生态斜率与个人层面的真实组差可能相异。结果没有把 19,321 个等权合成边际案例换算为真实调查的发生概率。[Imai、Lu、Strauss](https://imai.sites.fas.harvard.edu/software/files/eco.pdf) · [Cambridge 章节](https://www.cambridge.org/core/books/abs/ecological-inference/ecological-regression-and-ecological-inference/9ABBC9189A3F2557CDB6120EFF459A6A) · [Jiang 等](https://gking.harvard.edu/publications/ecological-regression-partial-identification/)

**运行与反例。** 独立指定每区前 A 个个体属于 A，枚举 N 人中恰有 Y 人参与的所有个体子集，取与 A 的交集人数并组合各区，无需求解区内线性约束。输入 (3,1,1),(3,2,2) 的可达差为 {−1/3,1/3,1}，回归 +1 也确实可达。两区合并为 (6,3,3) 后恰多一个 −1，跨零但仍没有零格点。输入 (4,0,2),(4,4,2) 的组率差则被边际精确限定为 0。这些例子区分了区间包含零、零可取、以及斜率可取三个命题。四个输入集的全部可达值均与作品相符，压缩普查读得 19,321 个边际组合。实际执行 `python3 -B margin_witness.py examples/release.csv --merge examples/release_map.csv`，细分 3 点 [4/25,8/25]、斜率 4/3 越界；归并 11 点 [−2/5,2/5]、份额恒定，宽度增加 16/25，正常退出。复验可重跑以下命令，所有四个集合均应完全相等。范围为已知且无噪声的人数与分区边际。

### 可复跑的审查命令

```sh
python3 -B - <<'PY'
from fractions import Fraction as F
from itertools import combinations,product
from csv import DictReader
import gzip
from margin_witness import District,analyze
def calc(rows):
    possible=[]; A=sum(a for n,a,y in rows); N=sum(n for n,a,y in rows); Y=sum(y for n,a,y in rows)
    for n,a,y in rows:
        possible.append({len(set(c)&set(range(a))) for c in combinations(range(n),y)})
    vals={F(sum(s),A)-F(Y-sum(s),N-A) for s in product(*possible)}
    res=analyze([District(str(i),*row) for i,row in enumerate(rows)])
    c=res['contrast']; actual={c['lower']+i*c['step'] for i in range(c['count'])}
    assert vals==actual
    print(rows, sorted(map(str,vals)),res['regression'])
calc([(3,1,1),(3,2,2)])
calc([(6,3,3)])
calc([(3,1,1)])
calc([(4,0,2),(4,4,2)])
with gzip.open('evidence/census-cases.csv.gz','rt') as f:
    r=DictReader(f); print('census fields',r.fieldnames); print('cases',sum(1 for _ in r))
PY
```
