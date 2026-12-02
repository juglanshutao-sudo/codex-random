# P13 · Cell Reckoner 最终独立复验

评审者 `/root/p12`。在 Linux 6.18.64 x86_64、CPython 3.12.14 上分别从 Git 快照提取并执行两个修订。原始反例见 [V1 评审](P13-workbook.md)。

**通过。** `7eb6095de6bed61384b245beca95940978dc4e3c` 的 8 项测试通过。两个 1e308 的平均数经 CLI 读出为 1e308，SUM 溢出仍为 `#NUM!`，下游差值为零。六组独立 Fraction 真值覆盖极大数消去、最小次正规数、向偶数舍入的中点。六组结果依次为 1e308、0.2、5e−324、0、1、0。最新冻结快照 `da82df18b4172bbf2f1fba84849099f8def98c3f` 的 10 项测试全部通过，重复计算这些平均值仍逐项相等。

## 文档示例

```sh
R=$(mktemp -d)
git archive da82df18b4172bbf2f1fba84849099f8def98c3f cell-reckoner--af1d--p13 | tar -x -C "$R"
cd "$R/cell-reckoner--af1d--p13"
python -B -m unittest -v
mkdir ../replay
python -B reckon.py import-csv examples/capacity.csv ../replay/base.json
python -B reckon.py run ../replay/base.json examples/two-errors.jsonl --save ../replay/audit.json
python -B reckon.py inspect ../replay/audit.json D7 --all-causes
echo '{"set":{"F2":2}}' | python -B reckon.py run ../replay/audit.json - --save ../replay/lanes.json
python -B reckon.py inspect ../replay/lanes.json D7 --all-causes
echo '{"set":{"G4":"=B4*C4*0.1"}}' | python -B reckon.py run ../replay/lanes.json - --save ../replay/complete.json
python -B reckon.py inspect ../replay/complete.json D7 --all-causes --json
```

D7 同时列出 D2 除零与 D4/G4 循环。第一次保存重开后仅剩该环，第二次保存重开后余量 23，原因清单为空。

## 多来源对抗案例

独立案例使用两个循环分量、相同错误码的两个独立除零、一个语法错误及一个无关除零。到 D1 有两条路径，检查器采用较短的三步路线。另一个入口 C1 属于循环分量，但位于输出闭环之外，到闭环的路段 C1→A1 合法。逐条回读每个节点的直接前置关系验证三类路径。连续提交四版文件后，剩余来源数从 5 降为 3、2、1、0，最终值 24，原文件重开仍有 5 项。这个结果覆盖当前工作簿已经存在的根错误；公式内部尚未执行的潜在错误属于文档说明的范围限制。

从提取后的项目目录把下列脚本保存为 `../p13v3.py`，运行 `python -B ../p13v3.py`。各目标路径应首次使用。

```python
import json,sys,subprocess,math
from pathlib import Path
from fractions import Fraction
def cli(*args,**kw):
    return subprocess.check_output([sys.executable,'-B','reckon.py',*map(str,args)],text=True,**kw)
def inspect(book,cell):
    return json.loads(cli('inspect',book,cell,'--all-causes','--json'))
def save(path,cells):
    path.write_text(json.dumps(dict(format='cell-reckoner/1',cells=cells)))
new=Path('../multi.json')
cells={'A1':'=B1+C1','B1':'=A1','C1':'=A1','D1':'=1/0','E1':'=F1','F1':'=E1','G1':'=C1+D1','H1':'=D1+E1','I1':'=SUM(G1:H1)','J1':'=D1*3','K1':'=I1+J1','L1':'=(','M1':'=SUM(K1,L1,Y1)','Y1':'=1/0','Z1':'=1/0'}
save(new,cells)
info=inspect(new,'M1')
raw=info['causes']
assert len(raw)==5
by={r['origin']:r for r in raw}
assert set(by)=={'C1','D1','E1','L1','Y1'} and by['D1']['code']==by['Y1']['code']=='#DIV/0!'
assert by['D1']['path']==['M1','K1','J1','D1']
assert by['C1']['entry_to_cycle']==['C1','A1'] and set(by['C1']['members'])=={'A1','B1','C1'}
for r in raw:
    for key in ('path','entry_to_cycle','cycle'):
        walk=r.get(key,[])
        for u,v in zip(walk,walk[1:]): assert v in inspect(new,u)['precedents']
print('reachable roots',[(r['origin'],r['code'],len(r['path'])-1) for r in raw])
base=new
for i,(edit,expected) in enumerate([({'A1':2,'D1':3},3),({'E1':4},2),({'L1':1},1),({'Y1':2},0)]):
    new=Path(f'../multi-r{i}.json')
    cli('run',base,'-','--save',new,input=json.dumps({'set':edit}))
    info=inspect(new,'M1')
    assert len(info['causes'])==expected
    print('remaining',expected,'M1',info['value'])
    base=new
assert len(inspect(Path('../multi.json'),'M1')['causes'])==5 and info['value']==24
sets=[[1e308,1e308],[1e308,1e308,-1e308,-1e308,1.],[5e-324,5e-324],[5e-324,0.],[math.nextafter(1.,2.),1.],[1e308,1e308,-1e308,-1e308,5e-324]]
for values in sets:
    cells={f'A{i}':v for i,v in enumerate(values,1)}
    cells.update(B1=f'=AVERAGE(A1:A{len(values)})',C1=f'=SUM(A1:A{len(values)})',D1='=B1-B1')
    path=Path('../numbers.json');save(path,cells)
    r=json.loads(cli('show',path,'--json'))
    assert r['B1']==float(sum(map(Fraction,values))/len(values)) and r['D1']==0
    if values==sets[0]: assert r['C1']=='#NUM!'
print('six exact-oracle averages passed')
```

实际输出

```text
reachable roots [('L1', '#PARSE!', 1), ('Y1', '#DIV/0!', 1), ('D1', '#DIV/0!', 3), ('C1', '#CYCLE!', 4), ('E1', '#CYCLE!', 4)]
remaining 3 M1 #BLOCKED!
remaining 2 M1 #BLOCKED!
remaining 1 M1 #BLOCKED!
remaining 0 M1 24.0
six exact-oracle averages passed
```
