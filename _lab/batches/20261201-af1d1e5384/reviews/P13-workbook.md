# P13 · Cell Reckoner · 工作簿独立评审

评审者 `/root/p12`，独立工作流、图算法和持久化检查。评审对象为 `c157a027063962dea8c4fea03b4d03ffacc46c47` 冻结快照。环境为 Linux 6.18.64 x86_64、CPython 3.12.14，使用标准库。以下命令在私有临时目录操作。

**V1 结论：需修复一个数值错误。** 两个有限数 `1e308` 的算术平均值可准确表示，但 `formula.py:evaluate` 先求和再除以个数，报告 `#NUM!`，引用这个平均值的格子被标为 `#BLOCKED!`。同一工作簿的等价公式 `=A1/2+A2/2` 返回 `1e308`。建议使用能处理求和中间溢出的平均数算法，分别复测大数、混合符号和最小次正规数，保留真实溢出 SUM 的错误行为。原始复现已发给作者。

## 真实命令回放

```sh
R=$(mktemp -d)
git archive c157a027063962dea8c4fea03b4d03ffacc46c47 cell-reckoner--af1d--p13 | tar -x -C "$R"
cd "$R/cell-reckoner--af1d--p13"
mkdir ../demo
python -B -m unittest -v
python -B reckon.py import-csv examples/capacity.csv ../demo/base.json
python -B reckon.py inspect ../demo/base.json D7
python -B reckon.py run ../demo/base.json examples/proposal.jsonl --save ../demo/review.json
python -B reckon.py inspect ../demo/review.json D7
python -B reckon.py run ../demo/review.json examples/repair.jsonl --save ../demo/fixed.json
python -B reckon.py inspect ../demo/fixed.json D7
echo '{"set":{"B4":0.6,"C4":22},"note":"time study"}' | python -B reckon.py run ../demo/fixed.json - --json
python -B reckon.py show ../demo/fixed.json --json
```

7 项原测试通过。实际显示余量 6 → 0 → `#BLOCKED!` → 2，增单步骤访问 4 格、复用 20 格，修复后的 D5 为 62。公开案例和训练数据限制与说明相符。最后一次从标准输入试算返回 −3.2，重新显示之前保存的文件时 D7 仍为 2。

## 对抗复现

将第一段存为 `../challenge13.py`，运行 `python -B ../challenge13.py`。该脚本调用真实 CLI，在两个互相独立的环组上分别验证每一条证据边与一条合流阻断路径；随后同时修复两环、重开新旧文件，尝试多行输入错误与重名目标。

```python
import hashlib,json,subprocess,sys
from pathlib import Path
def call(*args,input=None):
    return subprocess.run([sys.executable,'-B','reckon.py',*map(str,args)],input=input,text=True,capture_output=True)
root=Path('../challenge')
root.mkdir(exist_ok=True)
def book(name,cells):
    p=root/name
    p.write_text(json.dumps({'format':'cell-reckoner/1','cells':cells}))
    return p
base=book('graph.json',{'A1':'=B1+C1','B1':'=A1','C1':'=A1','D1':'=C1','E1':'=F1','F1':'=E1','G1':'=D1+E1','H1':10})
def inspect(path,cell):
    p=call('inspect',path,cell,'--json')
    assert p.returncode==0,p.stderr
    return json.loads(p.stdout)
for c in 'ABCDEFG':
    info=inspect(base,c+'1')
    path,cycle=info['path'],info['cycle']
    for u,v in zip(path,path[1:]): assert v in inspect(base,u)['precedents']
    for u,v in zip(cycle,cycle[1:]): assert v in inspect(base,u)['precedents']
    assert path[-1] in cycle and cycle[0]==cycle[-1]
    print(c,info['value'],path,info['members'])
revised=root/'graph-fixed.json'
p=call('run',base,'-','--json','--save',revised,input='{"set":{"A1":3,"E1":5}}\n')
assert p.returncode==0,p.stderr
print('reopened',inspect(revised,'G1')['value'])
assert inspect(revised,'G1')['value']==8 and inspect(base,'G1')['root_error']=='#CYCLE!'
badpath=root/'should-not-exist.json'
raw=base.read_bytes()
for badline in ['{"set":{"XFE1":1}}','{"set":{"B1":true}}','{"set":{"A1":3,"a1":4}}','{"set":{"B1":1,"B1":2}}','[', '{"set":{"A1":1e999}}']:
    p=call('run',base,'-','--save',badpath,input='{"set":{"A1":42}}\n'+badline)
    assert p.returncode==2 and 'line 2' in p.stderr and 'Traceback' not in p.stderr and not badpath.exists() and base.read_bytes()==raw
print('6 malformed second-line edits: status 2, source intact, no partial save')
p=call('run',base,'-','--save',revised,input='{"set":{"A1":42}}')
assert p.returncode==2 and inspect(revised,'G1')['value']==8
print('existing revision preserved')
edge=book('numeric.json',{'A1':1e308,'A2':1e308,'B1':'=AVERAGE(A1:A2)','C1':'=A1/2+A2/2','D1':'=B1-A1'})
p=call('show',edge,'--json')
print('finite mean',p.returncode,p.stdout.strip())
```

实际输出

```text
A #CYCLE! ['A1'] ['A1', 'B1', 'C1']
B #CYCLE! ['B1'] ['A1', 'B1', 'C1']
C #CYCLE! ['C1', 'A1'] ['A1', 'B1', 'C1']
D #BLOCKED! ['D1', 'C1', 'A1'] ['A1', 'B1', 'C1']
E #CYCLE! ['E1'] ['E1', 'F1']
F #CYCLE! ['F1'] ['E1', 'F1']
G #BLOCKED! ['G1', 'D1', 'C1', 'A1'] ['A1', 'B1', 'C1']
reopened 8.0
6 malformed second-line edits: status 2, source intact, no partial save
existing revision preserved
finite mean 0 {"A1": 1e+308, "B1": "#NUM!", "C1": 1e+308, "D1": "#BLOCKED!", "A2": 1e+308}
```

将第二段存为 `../graph13.py`，运行 `PYTHONPATH=. python -B ../graph13.py`。以自写可达性闭包作为独立 SCC 判定，在 100 批依赖变更后逐格检查成因、闭环与组成员。输出为 `1600 independent reachability, root-path and membership checks {'cycle': 692, 'blocked': 327, 'ok': 581}`。

```python
import random
from workbook import Workbook

rng=random.Random(91261)
keys=[f'A{i}' for i in range(1,17)]
graph={k:set() for k in keys}
book=Workbook({k:1 for k in keys})
counts={s:0 for s in ('cycle','blocked','ok')}
for turn in range(100):
    edited={}
    for u in rng.sample(keys,4):
        graph[u]=set(rng.sample(keys,rng.randrange(4)))
        edited[u]='='+'+'.join(sorted(graph[u])) if graph[u] else 1
    book.edit(edited)
    reach={}
    for u in keys:
        seen=set(); stack=list(graph[u])
        while stack:
            v=stack.pop()
            if v not in seen:
                seen.add(v);stack.extend(graph[v])
        reach[u]=seen
    for u in keys:
        info=book.explain(u)
        s='cycle' if u in reach[u] else 'blocked' if any(v in reach[v] for v in reach[u]) else 'ok'
        counts[s]+=1
        if s=='ok':
            assert isinstance(info['value'],(int,float))
            continue
        assert info['value']=={'cycle':'#CYCLE!','blocked':'#BLOCKED!'}[s]
        path,witness=info['path'],info['cycle']
        assert path[0]==u and path[-1] in witness and witness[0]==witness[-1]
        for walk in (path,witness):
            assert all(v in graph[x] for x,v in zip(walk,walk[1:]))
        pivot=witness[0]
        assert set(info['members'])=={k for k in keys if k in reach[pivot] and pivot in reach[k]}
print('1600 independent reachability, root-path and membership checks',counts)
```
