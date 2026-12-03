# 并行复制 · V1 独立复现

独立评审任务为复现与反例，评审人 `/root/repro_review`。批次 `20261202-f706594b80d9`，V1 冻结提交 `b065595fc3b5bc21707e6c9d6e767fda7ff8cb31`。在运行前将四个课题的 84 个受版本控制文件逐一按 Git blob 算法计算 SHA-1，与 `git ls-tree -r` 的记录核对，并在 `/tmp` 中运行核对过的副本。以下命令均在本课题的独立副本目录执行。Linux，CPython 3.12.14。 使用 Python 标准库。

## 回放原始证书

```sh
python -B copyfloor.py solve examples/cycle-with-fanout.json
python -B copyfloor.py study --out replay
cmp replay/cases.csv evidence/cases.csv
cmp replay/summary.json evidence/summary.json
python -B copyfloor.py solve examples/invalid-duplicate.json
```
样例三种调度分别 5/4/3 条，使用 2/1/0 个临时位置。288 个目标行、汇总与冻结证据逐字节一致。快照、贪心、精确搜索总数 1467、972、870。186 行贪心达到最优，102 行多一条。重复目标报 `duplicate destination a`，退出码 2。

## 独立图结构核对与六位置反例

从原始出口元组计数。每个必须改变的目的地至少要写一次。对于长度大于一、每个旧值均只有环内读取者的环，至少要额外做一次保留旧值的移动。以两项之和逐行对照 BFS 长度，288/288 相同。非恒等置换会在第一次覆写时丢失某个仍需保留的旧值；原始表中零临时不可达的 29 个目标恰为全部非恒等置换。

另外把两个存在扇出的交换并列，出口为 (b,a,a,e,d,d)，程序的快照与贪心分别产生 10 和 8 条。普通位置序列 ca、ab、bc、fd、de、ef（每对按目标、源）重放得到期望出口，六个可见输出均需改变，故 6 条已最优，贪心差 2。说明表中的差距上限 1 依赖 n≤4。原稿已声明这个范围。结论为 V1 通过复现，本角色无必修项。

```sh
python - <<'PY'
import csv, collections
rows=list(csv.DictReader(open('replay/cases.csv')))
def lower(g):
    in_target=collections.Counter(g)
    extra=0
    visited=set()
    for start in range(len(g)):
        if start in visited: continue
        i=start
        comp=set()
        while i not in visited and i not in comp:
            comp.add(i); i=g[i]
        if i in comp:
            cycle=[i]; nxt=g[i]
            while nxt!=i:
                cycle.append(nxt); nxt=g[nxt]
            extra+=len(cycle)>1 and all(in_target[v]==1 for v in cycle)
        visited.update(comp)
    return sum(i!=v for i,v in enumerate(g))+extra
print(len(rows),sum(lower(list(map(int,r['goal'].split())))!=int(r['bfs_moves']) for r in rows),sum((r['zero_slot_moves']=='')!=(r['kind']=='permutation' and int(r['changed'])>0) for r in rows))
import json
names=list('abcdef')
open('six.json','w').write(json.dumps(dict(registers=names,copies=[list(x) for x in ['ab','ba','ca','de','ed','fd']])))
PY
python copyfloor.py solve six.json --json > six-out.json
python - <<'PY'
import json
r=json.load(open('six-out.json'))
print(r['parallel_result'],[(k,v['moves'],v['scratch_used']) for k,v in r['schedules'].items()])
state=list('abcdef')
for d,s in ['ca','ab','bc','fd','de','ef']:
    state[ord(d)-97]=state[ord(s)-97]
print(state)
PY
```
