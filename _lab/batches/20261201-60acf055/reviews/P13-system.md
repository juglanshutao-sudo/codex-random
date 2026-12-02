# Binder Trace · 独立系统审查

评审 /root/p14。冻结 V1 提交 b4c2cf5a06d75cb8b65796b74ee8609d8316fd36，目录 /workspace/review60/V1-P13；CPython 3.12.14。检查 P13 提案中的有界全 β 规约、作用域、α 关系、策略、可复核 CLI 和持久化。评审未参与该项目的开发。阅读 binder.py、calculus.py、命名预言机、课堂样本与范围说明。

## 独立执行

从冻结目录运行 `python3 -B checks/check.py`，23570 次运行、41833 帧通过。运行 `python3 -B checks/session.py | cmp - evidence/session.txt`，实录一致，`sha256sum -c evidence/v1.sha256` 所列 22 个文件全部一致。

另以独立手算预期核查四种情形：

- `python3 -B binder.py trace '(λf x.f (f x)) (λg y.g (g (g y)))' --strategy outer --steps 100 --json`，以及换成 inner。数学预期为 Church 数字 9。将末帧与含 9 次 s 应用的 `λs z.s(s(s(s(s(s(s(s(s z))))))))` 使用 alpha 比对，两策略均 α 等价，分别花 8 和 6 步。
- 对 `λa b.(λx.λw.x (w a)) (λz.b z v0)` 按两策略运行一个 β 步，两个新结果同为 `λ.λ.λ.(λ.#2 #0 'v0) (#0 #2)`，自由名集合均为 {v0}，与独立命名期望 `λa b w.(λz.b z v0) (w a)` α 等价。一例同时覆盖移位、外围引用和新鲜回读名。
- 平衡实参中放 512 与 513 个自由叶，带入 `(λx.x x)` 并指定 1 步。前者生成 2047 节点、抵达正规形，后者因下一步超出 2048 节点保留单帧并报告 term_limit。
- 复制 capture.json 插入重复字段，并分别读取第 0、1 帧，得到下列 P13-S1/S2。

## 发现与修正目标

| 编号 | 位置、复现、影响 | 对作者 /root/p13 的修正建议 |
| --- | --- | --- |
| P13-S1 | 在 capture.json 中把最后的 `"status": "normal_form"` 换成 `"status":"step_limit", "status":"normal_form"`。运行 `python3 -B binder.py replay edited.json` 仍返回 0，并显示 normal_form。这份流包含两个冲突声明，跨 JSON 读取器可能得到相反终态，验证器却认可它。 | 读取所有嵌套对象时拒绝重复字段，加入顶层及帧内歧义回放测试。 |
| P13-S2 | `python3 -B binder.py replay evidence/capture.json --step 0` 高亮尚待本步执行的红式，底部显示 `normal_form ｜ 1 β steps`；第 1 帧也显示同一行。读取中间帧的学习者无法从底部分辨当前动作/已走步数和全程终态。 | 标明当前帧动作、位置与全程终态的归属，覆盖初始和中间帧教学回放。 |
 
另从教学参照比较，可考虑在一个 β 步中展示参数替换了哪个绑定引用、跨过了多少层绑定器，让学习者能从选中帧检查移位推理。所测 β 语义无阻断问题，以上回放问题发给作者与主智能体，V1 仍待修正而非最终验收。

独立探针按下文完整重现，使用冻结目录和私有临时目录。

~~~sh
mkdir -p /tmp/review-60-system-P13
cd /tmp/review-60-system-P13
cat > probe.py <<'PY'
import json, subprocess, sys
from pathlib import Path
root = Path(sys.argv[1])
cli = [sys.executable,'-B',str(root/'binder.py')]
def call(*args, expected=0):
    p = subprocess.run(cli+list(args),text=True,capture_output=True)
    assert p.returncode == expected,(args,p.returncode,p.stderr)
    return p.stdout if not expected else p.stderr or p.stdout

def trace(source, strategy='outer', budget=30):
    return json.loads(call('trace',source,'--strategy',strategy,'--steps',str(budget),'--json'))
for strategy in ('outer','inner'):
    exponent='(λf x.f (f x)) (λg y.g (g (g y)))'
    r=trace(exponent,strategy,100)
    nine='λs z.'+'s ('*9+'z'+')'*9
    assert r['status']=='normal_form' and 'alpha_equivalent' in call('alpha',r['frames'][-1]['term'],nine)
    print(strategy,'Church 3^2=9;',len(r['frames'])-1,'steps')
    t=trace('λa b.(λx.λw.x (w a)) (λz.b z v0)',strategy,1)
    got=t['frames'][-1]
    assert got['free']==['v0'] and 'alpha_equivalent' in call('alpha',got['term'],'λa b w.(λz.b z v0) (w a)')
    print(strategy,'cross-scope inner/outer references and fresh free v0 preserved:',got['indices'])
leaf='item'
while len(leaf)<3000: leaf='('+leaf+' '+leaf+')'
# Keep a boundary case with exactly 512 leaves (1,023 nodes); duplicating yields 2,047 nodes.
def balanced(n):
    return 'item' if n==1 else '('+balanced(n//2)+' '+balanced(n-n//2)+')'
for n,expected in ((512,'normal_form'), (513,'term_limit')):
    t=trace('(λx.x x) '+balanced(n),'outer',1)
    assert t['status']==expected
    print('copy',n,'leaves:',expected,'frames',len(t['frames']))
raw=(root/'evidence/capture.json').read_text()
path=Path(__file__).with_name('duplicate.json')
path.write_text(raw.replace('"status": "normal_form"','"status": "step_limit", "status": "normal_form"'))
r=subprocess.run(cli+['replay',str(path)],capture_output=True,text=True)
print('ambiguous duplicate status:',r.returncode,(r.stdout or r.stderr).splitlines()[-1]);
for n in (0,1):
    print('frame',n,call('replay',str(root/'evidence/capture.json'),'--step',str(n)).strip().splitlines()[-1])
PY
python3 -B probe.py /workspace/review60/V1-P13
~~~

## 最终复验 · V3

冻结提交 **b07c82f2ff6fd2bd0feee76454b8abe179e48843**，/workspace/review60/V3-P13，CPython 3.12.14。评审 /root/p14。与 V1 比较，binder.py 改了 JSON 读取和单帧呈现，calculus.py 增加带上下文的局部读回，lesson.py 是新增加的逐步代换解释。独立评审接受该 V3 在声明的课堂规模与两种有界策略范围内的实现，P13-S1 和 P13-S2 均已关闭。

- P13-S1 原冲突终态输入在 V1 返回 0，V3 返回 2 并指出 duplicate trace field 'status'。对原 V1 存档中帧内的 term 和 selected 分别插入冲突值，也均在产生标准输出前被拒绝。
- P13-S2 在 V3 打开原 V1 存档的第 0 帧得到 `frame 0 | reduce | 0 β steps taken`，第 1 帧得到 `frame 1 | normal_form | 1 β steps taken`。两次均明确另列完整轨迹终态与总步数。作者的中间帧、零预算回归亦通过。
- 使用 8 个开项、遮蔽、复制、丢弃或 Ω 相关项，两种策略，各运行 0 步与 3 步预算。独立遍历命名树、追踪源帧绑定器栈，在下一帧相应子树重新生成索引，与 V3 讲解逐处比对。共检查 32 次已执行动作、42 条代入位置、10 条外围引用回退、3 次丢弃、17 个 pending 及 15 个正规形。各条报告的源路径、目的路径、跨越深度、显示的子项与命名语义一致，pending 未声称已代换。
- 原独立 Church 9、跨作用域、扩张边界探针重跑一致。完整命名对照组重新通过 23572 次运行、41839 帧、18267 个 β 步；指纹清单与运行实录全部匹配。有限枚举与探针支持该版本接受，不构成所有输入的形式证明或学习效果评估。

从冻结 V3 目录实际运行：

~~~sh
python3 -B /tmp/review-60-system-P13/probe.py /workspace/review60/V3-P13
python3 -B checks/replay_regression.py
python3 -B checks/explain_check.py
python3 -B checks/check.py
python3 -B checks/session.py | cmp - evidence/session.txt
sha256sum -c evidence/v3.sha256
~~~

独立终验探针可在私有临时目录运行：

~~~sh
cd /tmp/review-60-system-P13
cat > finalprobe.py <<'PY'
import json, re, subprocess, sys
from collections import Counter
from pathlib import Path
root=Path(sys.argv[1])
sys.path[:0]=[str(root),str(root/'checks')]
from binder import record
from lesson import explain
import named_oracle as ref

def at(t, path):
    scope=[]
    for d in path:
        if d=='B':
            assert t[0]=='l'; scope.append(t[1]); t=t[2]
        else:
            assert t[0]=='a'; t=t[1 if d=='L' else 2]
    return t,scope

def index_fmt(t, scope, prec=0):
    if t[0]=='v':
        return '#'+str(scope[::-1].index(t[1])) if t[1] in scope else "'"+t[1]
    if t[0]=='l':
        s='λ.'+index_fmt(t[2],scope+[t[1]]); own=0
    else:
        s=index_fmt(t[1],scope,1)+' '+index_fmt(t[2],scope,2); own=1
    return '('+s+')' if own<prec else s

def leaves(t, p=''):
    if t[0]=='v': yield p
    elif t[0]=='l': yield from leaves(t[2],p+'B')
    else:
        yield from leaves(t[1],p+'L')
        yield from leaves(t[2],p+'R')

def addr(p):return '.'.join(['root',*p])
c=Counter()
cases=['λa b.(λx.λa.(x a) (λb.x (a b))) (λz.a (b (z v0)))',
       'λa.(λx.λx.x a) ((λu.u) d)', '(λx.λv0.x) v0',
       '(λx.x (λz.x)) ((λx.x) y)', '(λx.t) ((λf.f f) (λf.f f))',
       '(λx.x x) (λx.x x)', 'λx.y', '(λu.u) ((λv.v) ((λz.z) free))']
for src in cases:
  for mode in ('outer','inner'):
   for fuel in (0,3):
    frames=record(src,mode,fuel)['frames']
    for i,row in enumerate(frames):
        lines=list(explain(row))
        before=ref.read(row['term'])
        selected=ref.select(before,mode)
        assert row['selected']==(addr(selected) if selected is not None else None)
        if row['action']!='reduce':
            if selected is None: assert lines==['no redex in this frame']; c['normal']+=1
            else: assert lines==[f'pending redex at {addr(selected)}; no substitution performed']; c['pending']+=1
            continue
        red,env=at(before,selected)
        after=ref.read(frames[i+1]['term'])
        assert ref.equivalent(ref.rewrite(before,selected),after)
        expected=[]
        for rel in leaves(red[1][2]):
            source=selected+'LB'+rel
            dest=selected+rel
            leaf,sc=at(before,source)
            if leaf[1] not in sc: continue
            ix=sc[::-1].index(leaf[1]); crossed=rel.count('B')
            if ix<crossed: continue
            repl,newsc=at(after,dest)
            kind='replace' if ix==crossed else 'reindex'
            expected.append((kind,addr(source),str(ix),addr(dest),index_fmt(repl,newsc)))
        actual=[]
        for ln in lines:
            match=re.fullmatch(r'(replace|reindex)\s+(root(?:\.[BLR])*) #(\d+) → (root(?:\.[BLR])*) (.*?)\s+\|\s+(.+)',ln)
            if match:
                kind,p,ix,q,shown,note=match.groups()
                if kind=='replace':
                    assert int(re.search(r'crossed (\d+)',note)[1])==int(ix)
                actual.append((kind,p,ix,q,shown)); c[kind]+=1
        assert actual==expected,(src,mode,actual,expected)
        has_replacement=any(a[0]=='replace' for a in expected)
        assert any(l.startswith('discard') for l in lines) != has_replacement
        c['discard']+=not has_replacement; c['applied']+=1
print('Independent named-tree source/destination and rendered-index comparisons:',dict(c))
cli=[sys.executable,'-B',str(root/'binder.py'),'replay']
v1=Path('/workspace/review60/V1-P13/evidence/capture.json')
for step,act in [(0,'reduce'),(1,'normal_form')]:
    out=subprocess.check_output(cli+[str(v1),'--step',str(step),'--explain'],text=True)
    assert f'frame {step}  |  {act}  |  {step} β steps taken' in out
    assert 'complete trace  |  normal_form  |  1 β steps' in out
for old,new in [('"term":','"term":"wrong", "term":'),('"selected":','"selected":null, "selected":')]:
    tmp=Path(__file__).with_name('nested.json'); tmp.write_text(v1.read_text().replace(old,new,1))
    p=subprocess.run(cli+[str(tmp)],capture_output=True,text=True)
    assert p.returncode==2 and 'duplicate' in p.stderr and p.stdout==''
print('Original V1 archive reopens with separate frame and whole-trace statuses; both nested duplicate keys rejected.')
PY
python3 -B finalprobe.py /workspace/review60/V3-P13
~~~
