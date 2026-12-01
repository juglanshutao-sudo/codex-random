# P12 最终独立复验

评审人为 /root/p14，未参与 P12 设计、实现或先前评审。冻结提交 71596d96781c894945ef8f4a5c5267549c83bd51，项目树 3894dd83bc658cbf01d4f2d6d131df140a6379de，2026-12-01。独立副本环境为 Linux 6.18.64 x86_64、CPython 3.12.14、SQLite 3.53.1。检查 main.py 的 group、instance.py 的查询、行来源及全连接分支。运行 `sh verify.sh`，13 项测试、2048 个闭包、256 组候选键和 6 个样例证书重放通过。

以一个复合候选键 {A,B} 和一个名为 “A, B” 的单列候选键（额外包含一个有中文和双引号的依赖属性）经真实 CLI 输入。实际标准输出为：

```text
关系 {"A, B", A, B, "含\"引号"}
候选键  {"A, B"}、{A, B}
```

独立参照用 SQLite 空类型亲和性建表，刻意使用整数 0 与文本 "0"。三属性共有八种可能元组，对全部 256 个关系各试三种分解 AB/BC、A/B/C、AB/AC/BC；向非空关系插入重复源行，保留原始顺序。使用真实 SQL DISTINCT 与 NATURAL JOIN 构造每个分解的成员集合。对八个域内候选及一个域外候选检查 original/spurious/absent，同时按源行逐对验证 A→B，以便判断 lossy_witness。逐一核对每张子表返回的属性、投影值及以 1 起编号的首条真实来源记录。另核对全量 instance 的连接行数和新增元组集合。所有断言通过。

```text
SQLite 3.53.1; 768 instances; 6912 memberships; 18432 provenance checks; {'absent': 2736, 'original': 3072, 'spurious': 1104}
46656-row potential join: 2 输入或证书错误：自然连接中间结果超过 10000 行，请缩小实例 direct: spurious [1, 2, 3, 4, 5, 6]
```

末行是用六属性、六个单列分解、六条对角线为 0 的原始记录经 CLI 独立重跑，枚举完整连接触发原有上限。直接核对全零候选得到六个来源行及合法伪元组。以上小规模穷举不能替代一般情形的数学证明。判定：V1 属性名歧义已修正，V3 单元组核验的分类、约束与行来源均通过。

## 可重跑的独立比对

在项目根目录保存以下脚本，运行 `python3 -B independent.py`。新建的 large.json 与 large-rows.json 仅用于此复验。

```python
import itertools as it
import json
import sqlite3
import subprocess
import sys

from instance import inspect_instance, witness

special = ['A, B', 'A', 'B', '含"引号']
spec = dict(attributes=special, fds=[
    dict(lhs=['A, B'], rhs=['A','B','含"引号']),
    dict(lhs=['A','B'], rhs=['A, B','含"引号'])], parts=[special])
p = subprocess.run([sys.executable,'main.py','analyze','-'],input=json.dumps(spec), text=True,
                   check=True,capture_output=True)
print(p.stdout.splitlines()[0], p.stdout.splitlines()[1], sep='\n')
assert p.stdout.splitlines()[1]=='候选键  {"A, B"}、{A, B}'
assert json.dumps('含"引号', ensure_ascii=False) in p.stdout
con=sqlite3.connect(':memory:')
con.execute('create table R (A,B,C)')
attrs = list("ABC")
types = (0, '0')
universe = list(it.product(types, repeat=3))
tested = source_checks = 0
counts = {}
for split in [('AB','BC'),('A','B','C'),('AB','AC','BC')]:
    parts = [list(s) for s in split]
    spec = dict(attributes=attrs, fds=[dict(lhs=['A'],rhs=['B'])], parts=parts)
    sql = 'select distinct A,B,C from ' + ' natural join '.join('(select distinct '+','.join(s)+' from R)' for s in split)
    for mask in range(256):
        rows = [list(t) for i,t in enumerate(universe) if mask & (1 << i)]
        if rows: rows.insert(0, list(rows[-1]))
        con.execute('delete from R')
        con.executemany('insert into R values(?,?,?)', rows)
        oracle = set(con.execute(sql))
        original = set(map(tuple, rows))
        actual = inspect_instance(spec,rows)
        assert oracle-original == set(map(tuple, actual['extra']))
        assert len(oracle) == actual['joined_rows']
        legal = all(a[0]!=b[0] or a[1]==b[1] for a,b in it.combinations(rows,2))
        for t in universe+[(7,7,7)]:
            report = witness(spec,rows,list(t))
            expected = 'original' if t in original else 'spurious' if t in oracle else 'absent'
            assert report['classification'] == expected
            assert report['lossy_witness'] == (expected=='spurious' and legal)
            assert report['legal']==legal
            for part, match in zip(parts, report['parts'], strict=True):
                idx = [attrs.index(a) for a in part]
                assert match['attributes']==part and match['values']==[t[i] for i in idx]
                provenance = [k+1 for k,row in enumerate(rows) if all(row[i]==t[i] for i in idx)]
                assert match['source_row'] == next(iter(provenance),None)
                source_checks += 1
            tested += 1
            counts[expected]=counts.get(expected,0)+1
print(f"SQLite {sqlite3.sqlite_version}; 768 instances; {tested} memberships; {source_checks} provenance checks; {counts}")
large = dict(attributes=list("ABCDEF"),fds=[],parts=[[a] for a in 'ABCDEF'])
records = [[0 if i==j else i+1 for j in range(6)] for i in range(6)]
for n, value in [('large.json',large),('large-rows.json',records)]:
    with open(n,'w') as f: json.dump(value,f)
cli = [sys.executable,'main.py']
all_join = subprocess.run(cli+['instance','large.json','large-rows.json'],capture_output=True,text=True)
assert all_join.returncode==2 and "10000" in all_join.stderr
probe = subprocess.run(cli+['witness','large.json','large-rows.json','--tuple','[0,0,0,0,0,0]'],check=True,capture_output=True,text=True)
record = json.loads(probe.stdout)
provenance = [p['source_row'] for p in record['parts']]
assert record['lossy_witness'] and provenance == list(range(1,7))
print("46656-row potential join:", all_join.returncode, all_join.stderr.strip(), "direct:",record['classification'], provenance)
 ```
