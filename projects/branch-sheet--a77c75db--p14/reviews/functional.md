# P14 改算纸 · 独立功能评审

评审人 `/root/systems_review`，2026-12-01 UTC，未参与编写或修改项目。被审提交 `c3973ec50962205b376071b85d203577923f3ab5`，初始工作树干净。源路径 `projects/branch-sheet--a77c75db--p14`。在工作树之外的副本验证。Linux x86_64、CPython 3.12.14、仅 Python 标准库。

**结论：通过。** 重放器正确展示相同结果切换分支后的读取边、新旧依赖的重算差异、闭环、删除和恢复。独立四环多次批编辑和错误原子性检查通过。

## 主流程与作者证据

在项目目录执行下列命令，临时输出目录由 `d=$(mktemp -d)` 生成。

```sh
export PYTHONDONTWRITEBYTECODE=1
python sheet.py examples/switch.json > "$d/demo.txt"
cmp "$d/demo.txt" evidence/demo.txt
python sheet.py examples/switch.json --json > "$d/demo.json"
python -m unittest -v test_sheet differential
python evidence/v0_probe.py > "$d/v0.json"
python differential.py --seeds 64 --edits 75 > "$d/differential.json"
python footprint.py > "$d/footprint.json"
for f in v0 differential footprint; do cmp "$d/$f.json" "evidence/$f.json"; done
```

示例切换时 E1 仍为 36，重算 A1、D1、E1，新增 D1→C1 并撤销 D1→B1。随后修改 B1 仅重算其自身；将 C1 改为反向依赖 D1 时 E1 的见证为 C1→D1→C1；切回第一报价得到 60，删除报缺 B1，补回得到 54，再写入 18 时不触发重算。四份存档与实际重跑逐字节相同，12 项测试通过。64 组种子的 4,864 个快照零差异，6,834 次加边和 6,464 次删边。1,202 格脚本六种修改的启动数依次 1、3、402、1、2、0，整表切换增删各 400 条边。

## 自行构造的输入和可观察判据

四个 D 格成环。第 i 个公式为 `IF(A_i,D_next+1,B_i)`，另有 `E1=D1+D1`。自行用最长四步的行走从 A、B 原值推算每个 D 的值、缺失地址或完整有向环；单独从上一步公开快照推算反向闭包。开关整体合环，再以删除 B3 的同一批编辑开环，随后补回 B3。随机种子 14093 追加 1,500 次开关、覆盖、删格、补格批处理。逐步断言实际值、错误见证、读取边、启动集合、失效集合、增删边，与独立判据相同。

```text
{'updates': 1503, 'noops': 162, 'cycle_snapshots': 106, 'missing_snapshots': 366}
rejected atomic multi-edit: A2: expected a number, reference or IF, found ','
2 '' input error: duplicate normalized address A1
2 '' input error: duplicate JSON key A1
2 '' input error: edit 2: B1: expected a number, reference or IF, found ','
```

库内同批首先给 B1 有效新值、随后给 A2 非法公式，异常后整份公开快照保持原值。CLI 的大小写重复地址、重复键及后续无效事件均得到退出码 2，标准输出为空。独立判据见附录，项目目录中以 `python -B review.py` 运行。

## 来源

核阅日期 2026-12-01。HyperFormula 原报告日期为 2020-05-04，示例确实涉及条件未选中时的自引用错误；报告显示另一项测试时代的产品选择，足以说明教学场景。Microsoft 官方文档对依赖树、计算链、直接和间接脏格的说明与项目引用一致。分支选择和读取时间线是本项目实际可验证的内容。[HyperFormula #336](https://github.com/handsontable/hyperformula/issues/336) · [Excel Recalculation](https://learn.microsoft.com/en-us/office/client-developer/excel/excel-recalculation)

文件 SHA-256：`differential.json` 为 `b9321e64e4c33305470eb121246e8a487130af34621daff09f851f6ce3085501`，`footprint.json` 为 `7b0b1ab6f25a9808a815f37c45208674da6b92cfe8d5e5da9b0eeb58d66380ae`。

<details>
<summary>完整独立复验脚本</summary>

```python
import json, pathlib, subprocess, sys, random
p=pathlib.Path.cwd()
sys.path.insert(0,str(p))
from sheet import Workbook

# A hand-built ring of independent switchable formulas. Obtain expected values
# with scalar arithmetic and a count-to-4 rotation, without reading formula ASTs.
N=4
switch=[0]*N
data=[2,3,5,7]
names=lambda col,i: f'{col}{i+1}'
cells={}
for i in range(N):
    cells[names('A',i)]=switch[i]
    cells[names('B',i)]=data[i]
    cells[names('D',i)]=f'=IF(A{i+1},D{(i+1)%N+1}+1,B{i+1})'
cells['E1']='=D1+D1'
w=Workbook(cells)
rng=random.Random(14093)
def check():
    expected={}
    reads={}
    for k in range(N):
        n=k
        for hops in range(N):
            if not switch[n]:
                expected[names('D',k)]=({'error':'#REF!','cell':names('B',n)} if data[n] is None else data[n]+hops)
                break
            n=(n+1)%N
        else: expected[names('D',k)]={'error':'#CYCLE!','cycle':['D1','D2','D3','D4','D1']}
        reads[names('D',k)]=[names('A',k), names('D',(k+1)%N) if switch[k] else names('B',k)]
    expected['E1']=expected['D1'] if isinstance(expected['D1'],dict) else 2*expected['D1']
    reads['E1']=['D1']
    snap=w.snapshot()
    assert all(snap['values'][k]==v for k,v in expected.items())
    assert all(snap['reads'][k]==v for k,v in reads.items())
    return snap
counts={'updates':0,'noops':0,'cycle_snapshots':0,'missing_snapshots':0}
def edit(ch):
    before=check()
    old={k:set(v) for k,v in before['reads'].items()}
    previous={names('A',i):switch[i] for i in range(N)}|{names('B',i):data[i] for i in range(N)}
    changed={k for k,v in ch.items() if v!=previous[k]}
    dirty=set(changed)
    while True:
        enlarged=dirty|{k for k,refs in old.items() if dirty & refs}
        if enlarged==dirty: break
        dirty=enlarged
    for k,v in ch.items():
        where=int(k[1:])-1
        if k.startswith('A'): switch[where]=v
        else: data[where]=v
    tr=w.edit(ch)
    after=check()
    expected={(k,b) for k,vs in after['reads'].items() for b in vs}
    earlier={(k,b) for k,vs in old.items() for b in vs}
    assert set(tr['edited'])==changed and set(tr['invalidated'])==dirty
    assert set(tr['evaluated'])==dirty&after['values'].keys()
    assert set(map(tuple,tr['added']))==expected-earlier
    assert set(map(tuple,tr['removed']))==earlier-expected
    counts['updates']+=1
    counts['noops']+=not changed
    counts['cycle_snapshots']+=any(isinstance(v,dict) and v['error']=='#CYCLE!' for v in after['values'].values())
    counts['missing_snapshots']+=any(isinstance(v,dict) and v['error']=='#REF!' for v in after['values'].values())
edit({f'A{i+1}':1 for i in range(N)})
edit({'A3':0,'B3':None})
edit({'B3':8})
for t in range(1500):
    edits={}
    for _ in range(rng.randrange(1,6)):
        i=rng.randrange(N)
        if rng.randrange(2): edits[names('A',i)]=rng.randrange(2)
        else: edits[names('B',i)]=rng.choice((None,0,2,3,5,7,11))
    edit(edits)
print(counts)
before=w.snapshot()
try: w.edit({'B1':85,'A2':'=IF(1,,9)'})
except ValueError as e: print('rejected atomic multi-edit:',e)
else: raise AssertionError()
assert before==w.snapshot()

for raw in ['{"cells":{"A1":0,"a1":1}}','{"cells":{"A1":1,"A1":2}}','{"cells":{"A1":2},"edits":[{"set":{"A1":5}},{"set":{"B1":"=IF(1,,9)"}}]}']:
    r=subprocess.run([sys.executable,str(p/'sheet.py'),'-','--json'],input=raw,capture_output=True,text=True)
    assert r.returncode==2 and not r.stdout
    print(r.returncode,repr(r.stdout),r.stderr.strip())
```

</details>
