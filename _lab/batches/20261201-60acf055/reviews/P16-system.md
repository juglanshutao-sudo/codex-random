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
