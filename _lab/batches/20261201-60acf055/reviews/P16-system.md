# P16 独立系统审查

评审任务 `/root/p15`，负责人 `/root/p16`。绑定 V1 快照 `/workspace/review60/V1-P16`，提交 `8bbdb48c09e9a32324bd1dfc3d1ecc2a68529959`。核对输入、拓扑证书、边界、复合曲面、实际 OBJ 和诊断。

## V1 检查与实测

从快照根目录运行 `python -B -m unittest discover -s tests -v`，11 项通过。先从评审临时目录运行绝对 tests 路径会使 6 个导入依赖当前目录的测试失败；按 README 指定的起点重跑全部通过。`python -B tests/oracle.py` 报告五点 1,023 个子集及射影平面。独立运行 `python -B evidence/workflow.py` 得到原 OBJ 文件保护验证，重开夹点诊断的两个面在第 9、10 行，原文件摘要 be9e58781f2fd3f69b7e20b348de0d0bd7c16905726a217a5c38412fc70856c9。

另从正常 CLI 输入生成两个环面的连通和、三孔环面、闭 Klein 瓶。分别按四个种子重新标号、随机翻转与打乱面序。共十二种报告全部符合解析 χ、亏格与边界数。直接从原始面序列逐边复算 flip 证书、冲突回路所列边的方向异或和完整边界覆盖。三片面仅共顶点给出三个独立扇，抑制亏格。下方是这次运行的脚本，保存为 audit.py 后使用 `python -B audit.py /workspace/review60/V1-P16`。所有生成网格都由 stdin 传递。执行环境 CPython 3.12.14。

## P16-S1 · OBJ 坐标接受 Python 数字下划线

三顶点三角形首条记录为 `v 1_0 0 0`，`--require manifold` 退出 0。点坐标经 Python float() 解析时会接受编程语言的数字分隔符，超出 OBJ 小数与科学记数法的正常语法。结果会让格式错误的模型得到成功审计。建议对文本坐标采用显式有符号十进制/指数语法，保留负号、小数点和指数的合法变体。负责人 `/root/p16`。

## P16-S2 · 有限 JSON 整数坐标被误报为非有限

将正常三角形的第一个坐标设为 `10**400`（写出的 JSON 是十进制整数字面量），工具退出 2，提示 `coordinates must be finite numbers`。数值是有限整数且拓扑过程无需坐标精度。建议 JSON 整数按精确类型验证，对浮点数单独检查有限性。两项输入问题已直接交付负责人，待修复版本复核。核心拓扑用例通过；此审查只检验组合面片，未检验几何交叉等注册范围外的性质。

<details><summary>独立探针</summary>

```python
import collections
import json
import random
import subprocess
import sys
from pathlib import Path
root = Path(sys.argv[1])
exe = [sys.executable, '-B', str(root/'hemisphere.py')]
def run(faces):
    p = subprocess.run(exe+['-','--format','json','--json'],input=json.dumps(faces),text=True,capture_output=True,check=True)
    return json.loads(p.stdout)['components'][0]
def edge(v,w):
    return tuple(sorted((v,w)))
def edges(f):
    return list(zip(f,f[1:]+f[:1]))
def tiled(w,h,twist=False):
    def v(i,j):
        if twist and j==h:
            i = -i
        return i%w + w*(j%h)
    return [[v(x,y),v(x+1,y),v(x+1,y+1),v(x,y+1)] for y in range(h) for x in range(w)]
def verify(faces,chi,bounds,orientable,genus,seed):
    rng = random.Random(seed)
    labels = list({v for f in faces for v in f})
    renamed = rng.sample(range(len(labels)*4),len(labels))
    m = dict(zip(labels,renamed))
    shuffled = [[m[v] for v in face[::rng.choice((-1,1))]] for face in faces]
    rng.shuffle(shuffled)
    c = run(shuffled)
    assert (c['manifold'],c['chi'],len(c['boundary_loops']),c['orientable'],c['genus']) == (True,chi,bounds,orientable,genus)
    incidence = collections.defaultdict(list)
    for k,face in enumerate(shuffled):
        for a,b in edges(face):
            incidence[edge(a,b)].append((k,a,b))
    seen = collections.Counter()
    for loop in c['boundary_loops']:
        assert loop[0]==loop[-1]
        seen.update(edge(a,b) for a,b in zip(loop,loop[1:]))
    assert seen==collections.Counter(k for k,l in incidence.items() if len(l)==1)
    if orientable:
        flip = set(c['flip_faces'])
        assert len(flip)<=len(faces)//2
        for ((i,a,b),(j,c0,d)) in (v for v in incidence.values() if len(v)==2):
            assert ((i in flip) ^ (j in flip)) == (a==c0)
    else:
        steps = c['conflict_cycle']
        assert sum(s['xor'] for s in steps)%2
        for s,t in zip(steps,steps[1:]+steps[:1]):
            assert s['to']==t['from']
            (i,a,b),(j,c0,d) = incidence[tuple(s['edge'])]
            assert {i,j}=={s['from'],s['to']} and s['xor']==int(a==c0)
a=tiled(7,6)
holes=[q for i,q in enumerate(a) if i not in (8,11,31)]
# Remove one quad from each of two separate tori and identify the two boundary 4-cycles.
b=[[v+100 for v in f] for f in tiled(6,5)]
bridge=dict(zip(b[0],a[0][::-1]))
double=a[1:]+[[bridge.get(v,v) for v in f] for f in b[1:]]
for seed in (13,29,51,900):
    verify(double,-2,0,True,2,seed)
    verify(holes,-3,3,True,1,seed)
    verify(tiled(7,6,True),0,0,False,None,seed)
pinch=run([[0,1,2],[0,3,4],[0,5,6]])
assert (pinch['manifold'],pinch['orientable'],pinch['genus'])==(False,None,None)
assert pinch['bad_vertices']==[dict(vertex=0,fans=[[0],[1],[2]],degree_one=[1,2,3,4,5,6],branch_degrees=[])]
print('12 relabelled/reversed genus-2, three-hole torus, Klein bottle probes; all boundary/flip/conflict certificates replayed. Three-fan pinch detected.')
bad='v 1_0 0 0\nv 0 1 0\nv 0 0 1\nf -3 -2 -1\n'
p=subprocess.run(exe+['-','--format','obj','--require','manifold'],input=bad,text=True,capture_output=True)
print(f'malformed OBJ coordinate 1_0 accepted? exit={p.returncode} / '+p.stdout.splitlines()[0])
huge={'vertices':[[10**400,0],[0,1],[1,0]],'faces':[[0,1,2]]}
p=subprocess.run(exe+['-','--format','json','--json'],input=json.dumps(huge),text=True,capture_output=True)
print(f'finite integer coordinate 10^400: exit={p.returncode} {p.stderr.strip()}')

```

</details>

## V3 独立最终复验 · 通过

评审任务 `/root/p15`，冻结源码提交 **398f0987f3f8b416085f5c35b5183f42d7faf3a2**，根目录 `/workspace/review60/V3-P16`。实际检查新 `certificates.py`（SHA-256 35ed416b885e52ca449a104adff291fb7bb53d93f886f9133217a37cb6d51531）、新数字解析器与 CLI `--verify` 路径。新核验器复用简单面环输入校验，独立用并查集构建联通关系，并沿给定原始面验证证书，未调用主分析器。复核时未修改任何被评源码或样本。

- **P16-S1 关闭。** 包括 `1_0` 的 3 种无效 OBJ 坐标被拒，退出 2。另测合法的 `+.5E-1`、`-2.` 和 `1e+400`，均通过。
- **P16-S2 关闭。** 以 2、3、4 维坐标依次输入 10 的 400 次方的十进制整数、`1e+500` 和 `2.5e-800`，9 种情况均通过，退出 0。
- 重新生成四组标签/面序/绕序的双环面连通和、三孔环面与 Klein 瓶，12 个样本的不变量与定向证明再次逐边通过。三扇夹点诊断正确。独立 CLI 读回 V1 原版 Szilassi 报告，两个快照保存的报告逐字节一致，摘要为 1c3f4444aa52629ea51596bcea1683a5b02e6f3e8b47e80cad4158b1404735d9。
- 原始报告、整分量翻转、同时旋转/反转/调换三个边界圈、整条 Klein 瓶冲突回路逆行均获接受。改错一个翻转定位边 (3,9)，遗漏一圈定位 4 条遗漏边，改错 χ、冲突异或、坏顶点、片组、整数/布尔类型或孤立区间均拒绝（退出 1）。
- 写入相同面索引和行号、移动所有三维顶点后原证书仍通过；仅在 OBJ 首行前加入注释即检测到 face_lines 不符。故证书绑定组合拓扑声明及 OBJ 行号，不跟踪几何位置或完整文件字节。混合有效/无效分量的正确报告可通过核验，同时叠加 `--require manifold` 时依约退出 1。
- 从外部工作目录重新运行全套 18 项，全部通过。项目自带的有理数判据与穷举脚本报告 1,024 个报告重放成功。独立复验未发现注册范围内遗留阻塞项。本结论限上述冻结源码、组合语义与运行环境 CPython 3.12.14。

实际命令如下，两个评审脚本的代码分别附于本报告 V1、V3 两节。

```sh
cd /tmp/review-60-system-P16
python -B final.py /workspace/review60/V3-P16
python -B -m unittest discover -s /workspace/review60/V3-P16/tests -v
python -B /workspace/review60/V3-P16/tests/oracle.py
cmp /workspace/review60/V1-P16/evidence/szilassi-report.json /workspace/review60/V3-P16/evidence/szilassi-report.json
```

<details><summary>V3 独立验收脚本 final.py</summary>

```python
import copy
import json
from pathlib import Path
import subprocess
import sys
root=Path(sys.argv[1])
project=[sys.executable,'-B',str(root/'hemisphere.py')]
path=Path('certificate.json')
def cmd(args, expected, input=None):
    p=subprocess.run(project+list(map(str,args)),input=input,text=True,capture_output=True)
    assert p.returncode==expected and 'Traceback' not in p.stderr, (args,p.returncode,p.stderr)
    return p
def fresh(mesh):
    return json.loads(cmd([mesh,'--json'],0).stdout)
def check(label,mesh,report,code,extra=()):
    path.write_text(json.dumps(report))
    p=cmd([mesh,'--verify',path,'--json',*extra],code)
    print(label, p.returncode, p.stderr.strip() or p.stdout.strip().replace('\n',''))
    if code==0:
        assert json.loads(p.stdout)['verified'] is True
    return p

# Reuse only the completed independent generators and topological checks from V1.
exec(Path('audit.py').read_text().split("bad='v 1_0")[0])
for token in ['1_0','1e','+NaN']:
    obj=f'v {token} 0 0\nv 0 1 0\nv 0 0 1\nf -3 -2 -1\n'
    cmd(['-','--format','obj'],2,obj)
for token in ['+.5E-1','-2.','1e+400']:
    obj=f'v {token} 0 0\nv 0 1 0\nv 0 0 1\nf -3 -2 -1\n'
    cmd(['-','--format','obj','--require','manifold'],0,obj)
for dimension in [2,3,4]:
    for v in [str(10**400),'1e+500','2.5e-800']:
        coords=','.join([v]+['0']*(dimension-1))
        body='{"vertices":['+','.join(['['+coords+']']*3)+'],"faces":[[0,1,2]]}'
        cmd(['-','--format','json','--require','manifold'],0,body)
print('P16-S1/S2: 3 invalid OBJ forms rejected; 3 valid OBJ forms and 9 JSON profiles accepted.')
# Reopen original report, check allowed global flips and OBJ row mapping.
old=json.loads((root/'evidence/szilassi-report.json').read_text())
mesh=root/'examples/szilassi.obj'
check('V1 Szilassi report on V3 source mesh',mesh,old,0,('--require','closed-orientable'))
alt=copy.deepcopy(old)
c=alt['components'][0]
c['flip_faces']=sorted(set(c['face_ids'])-set(c['flip_faces']))
check('global reversal',mesh,alt,0)
obj=mesh.read_text()
source=Path('edit.obj')
source.write_text('\n'.join('v 999 99 9' if row.startswith('v ') else row for row in obj.splitlines())+'\n')
check('coordinates moved',source,old,0)
source.write_text('# new provenance row\n'+obj)
check('OBJ line provenance changed',source,old,1)
changed=copy.deepcopy(old)
changed['components'][0]['flip_faces']=[2]
check('one invalid reversal',mesh,changed,1)
for name,faces in [('double',double),('holes',holes),('klein',tiled(7,6,True))]:
    mesh=Path(name+'.json')
    mesh.write_text(json.dumps(faces))
    report=fresh(mesh)
    check(name+' native',mesh,report,0)
    c=report['components'][0]
    if name=='double':
        c['chi']+=1
        check(name+' chi corrupted',mesh,report,1)
    elif name=='holes':
        loops=c['boundary_loops']
        c['boundary_loops']=[loop[1:-1]+loop[:2] for loop in reversed([q[::-1] for q in loops])]
        check('all loops reversed, reordered, rotated',mesh,report,0)
        c['boundary_loops'].pop()
        check('omitted boundary',mesh,report,1)
    else:
        cy=c['conflict_cycle']
        c['conflict_cycle']=[dict(step, **{'from':step['to'],'to':step['from']}) for step in reversed(cy)]
        check('whole conflict walk reversed',mesh,report,0)
        c['conflict_cycle'][0]['xor']^=1
        check('parity invalid',mesh,report,1)
mesh=Path('mixed.json')
mesh.write_text(json.dumps({'vertex_count':600,'faces':[[0,1,2],[0,3,4],[0,5,6],[50,51,52]]}))
mixed=fresh(mesh)
check('mixed invalid and valid',mesh,mixed,0)
check('correct certificate fails declared manifold gate',mesh,mixed,1,('--require','manifold'))
for field,val in [('F',True),('bad_vertices',[]),('edge_connected_sheets',[[0,1,2]])]:
    false=copy.deepcopy(mixed);false['components'][0][field]=val
    check('mixed false '+field,mesh,false,1)
mixed['unused_vertex_ranges']=[]
check('false sparse provenance',mesh,mixed,1)

```

</details>
