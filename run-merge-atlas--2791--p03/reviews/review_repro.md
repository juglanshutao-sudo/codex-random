# P03 · 复现、正向穷举与磁盘回执界限

独立评审者 `/root/review_repro`，未参加项目实现。冻结代码 `e5da26a49da4fc56c880977007d8d9c8a6cb3a7f`。在 Linux x86_64、CPython 3.12.14 上把冻结树单独复制到临时目录，从副本执行以下命令。判定仅适用于这个提交。

## 从比较表到磁盘有效载荷

运行 `python -B -m unittest -v`、`python -B reproduce.py --check` 均退出 0。六项测试通过，43 个布局 × 4 个扇入、172 行比较，96 项预算校验。六个产物逐字节吻合。Canterbury 回放的最终 SHA-256 为 `a1a02a45d9abfda2befa8875a346955a5b61f3fc2d14f8806317bdb8fe340069`。

独立核验从单个原始段出发，枚举每步任意 2 到 k 个当前节点的合并，把成本累加并记录达到终态的高度。它没有调用作者的叶集分区或 Kraft 过程。100 个随机多重集、343 个预算全部吻合，包含零长、重复长和扇入超过段数。二路 [1,1,2,5] 的预算 2/3 最优写量为 18/15。对工作量与关键路径的无条件同序推论存在实证反例。

## 回执处理边界

运行下列命令从正常入口导出带磁盘回执的计划，仅改回执里总写量，实际 CLI 仍返回 0 和 `{"verified": true, "budgets_checked": 4}`。

```sh
python -B atlas.py plan --disk --fanin 2 1 1 2 5 > receipt.json
python -c "import json,pathlib; p=pathlib.Path('receipt.json'); d=json.loads(p.read_text()); d['disk']['shortest']['written']=999999; p.write_text(json.dumps(d))"
python -B atlas.py verify receipt.json
```

同一文件的数学见证仍正确，shortest 仅写 15 字节。帮助中 verify 声明的是计划和最优值验证，程序未核验附带的磁盘逐步回执，但统一的 verified 字段容易让读者误读。建议标注该字段的核验范围，或对回执成本、输出长度与摘要之间可独立检查的一致性进行验证。核对设备写回耗时另需实测。

判定：数学前沿、重放和实际生成的磁盘结果通过；核验输出需澄清对附带回执的保证。V3 可加入有限并行工人的实际关键路径与工期，分别度量树深、写量及工作分配。

## 独立核验程序

在项目根目录把下列内容存为 `review_probe.py` 后运行 `python -B review_probe.py`。

```python
from functools import cache
from itertools import combinations
from random import Random
from atlas import analyze
@cache
def visit(state,k):
    if len(state)==1:
        return {state[0][1]:0}
    table={}
    for arity in range(2,min(k,len(state))+1):
        for ids in combinations(range(len(state)),arity):
            merged=sum(state[i][0] for i in ids)
            height=1+max(state[i][1] for i in ids)
            nxt=[s for i,s in enumerate(state) if i not in ids]+[(merged,height)]
            for h,cost in visit(tuple(sorted(nxt)),k).items():
                table[h]=min(table.get(h,float("inf")),cost+merged)
    return table
rng=Random(2791123); budgets=0
for i in range(100):
    weights=[rng.randrange(9) for _ in range(rng.randint(1,6))]; k=rng.choice((2,3,4,9))
    f=analyze(weights,k)["frontier"]; opt=visit(tuple(sorted((w,0) for w in weights)),k)
    for d,row in enumerate(f):
        assert row["minimum_written"]==min((v for h,v in opt.items() if h<=d),default=None)
        budgets+=1
print("100 multisets,",budgets,"depth budgets matched independent forward enumeration")

```
