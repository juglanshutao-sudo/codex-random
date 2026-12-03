# P01 独立复现与反例评审 · V1

基准与混合维度的数学结果通过。JSON 导出对合法的大整数子式未完成，需修正后复验。

批次 20261202-9b6d7c，任务 /root/review_reproduce，未参与项目实现。代码冻结于 `49be32bb65f9b5f764b38ff91ee45418713b3765`，项目树 `12793f86602d388d1bc7d11550509358852830c7`。在 Linux 6.18.64 x86_64、Python 3.12.14 上，从该提交逐项用 git ls-tree 与 git cat-file 导出对象到空临时目录运行。独立检验用到的额外数值库为 NumPy 2.3.5、SciPy 1.17.0 或 SymPy 1.14.0，均为评审环境工具。

## 证据

在项目根执行 `python -B experiment.py --limit 120 --primes 2 3 5 7 --out ../out01`。重开并用 cmp 比较 panels、groups、observations 三表，均与冻结版本逐字节相同。8 项 unittest 和 oracle.py 均正常退出。直接按 1…120 各个整数的整除掩码分组，四个前缀面板的桶数为 2、4、8、15，碰撞对数为 3540、1940、1300、957。非素数 4 的输入在 CLI 上收到明确错误。

为了尝试推翻从整链群得出的跨维度结论，我构造了秩为 (2,5,3) 的三项复形。第一张边界的两个非零对角系数为 6、30，第二张映入其核的另两条坐标轴，以 10、40 为系数。可直接分解出 H₀=Z/6⊕Z/30、H₁=Z⊕Z/10⊕Z/40、H₂=Z。用种子 1601 独立生成 12 组三个维度的整数初等行变换，将两张边界同时换基。12 次通过 CLI 重开的整数群均正确。F₂、F₃、F₅、F₇ 的三个维数依次为 (2,5,3)、(2,3,1)、(1,4,3)、(0,1,1)。

### 可复现问题

给出合法的 3×3 边界 10¹⁵⁰⁰ I，元素均可在默认 Python 3.12 的 4300 位解析限制内读入。按项目约定，JSON 应包含 Δ₃ = 10⁴⁵⁰⁰ 及三个不变因子 10¹⁵⁰⁰。普通文本模式正常返回；`--json` 在数据计算成功后以退出码 1 及 ValueError 回溯退出，stdout 为空。汇总表中的整数确需 4501 位。默认 Python 3.11+ 的整数转十进制保护在序列化中生效。建议使受支持输入具有可重开的完整 JSON，或在公开接口上明确界定数值范围并在超过时返回约定的错误。复测时应逐项比较三个不变因子与 Δ₃。

## 独立检验代码

将下面代码保存为项目目录旁的 `p01_probe.py`。先按上文将实验重生在同级输出目录，再执行 `OPENBLAS_NUM_THREADS=1 python -B p01_probe.py`。脚本从公开接口和导出数据取值。

```python
import csv, json, math, pathlib, random, subprocess, sys
from collections import Counter
from sympy import Matrix, eye, zeros
root=next(pathlib.Path(__file__).parent.glob('*--p01'))
out=root.parent / 'out01'
primes=(2,3,5,7)
classes=[Counter(tuple(d%p==0 for p in primes[:n]) for d in range(1,121)) for n in range(1,5)]
pairs=[sum(math.comb(m,2) for m in c.values()) for c in classes]
print('independent class counts', [len(c) for c in classes], 'pairs', pairs)
assert pairs==[3540,1940,1300,957]
rng=random.Random(1601)
def basis(n):
    P=eye(n)
    for _ in range(14):
        i,j=rng.sample(range(n),2)
        P[i,:]+=rng.choice([-2,-1,1,2])*P[j,:]
    return P
for trial in range(12):
    # d1 has diag(6,30) on first two directions; d2 maps to two others,
    # with factors 10,40; its final source coordinate and a C1 line stay free.
    P,Q,R=[basis(n) for n in (2,5,3)]
    u=zeros(2,5); u[0,0]=6; u[1,1]=30
    v=zeros(5,3); v[2,0]=10; v[3,1]=40
    serialize=lambda a:[[int(x) for x in row] for row in a.tolist()]
    path=out/'basis.json'
    path.write_text(json.dumps(dict(cells=[2,5,3],boundaries=[serialize(P*u*Q.inv()),serialize(Q*v*R.inv())])))
    data=json.loads(subprocess.check_output([sys.executable,'-B','shadow.py',str(path),'--primes','2','3','5','7','--json'],cwd=root))['results'][0]
    assert [(c['free_rank'],c['torsion_orders']) for c in data['integral']]==[(0,[6,30]),(1,[10,40]),(1,[])]
    observed={p:[x['dimension'] for x in data['fields'][str(p)]['homology']] for p in primes}
    assert observed=={2:[2,5,3],3:[2,3,1],5:[1,4,3],7:[0,1,1]}
print('12 basis changes passed',observed)
path=out/'large.json'; a=10**1500
path.write_text(json.dumps({'cells':[3,3],'boundaries':[[[a,0,0],[0,a,0],[0,0,a]]]}))
r=subprocess.run([sys.executable,'-B','shadow.py',str(path),'--primes','2','--json'],cwd=root,capture_output=True,text=True)
print('large CLI',r.returncode,len(r.stdout),r.stderr.splitlines()[-1:])
```
