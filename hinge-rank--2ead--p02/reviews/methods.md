# P02 铰架秩证 · 方法与实现独立审查

审查者 `/root/research_method`，于 2026-12-03 使用同一云机独立重建基线和附加探针。审查者未实现或修改项目代码。本记录绑定下列长证书修正版本源码与数据。环境为 Linux、CPython 3.12.14。 独立矩阵参照使用 SymPy 1.14.0。

**结论：在声明范围内获得支持。** 总杆数、Laman 一般秩和给定坐标的雅可比秩在同一组边、同一批样例上比较。候选撑杆各自相对于同一基准。八个专门构造的例子验证误判可以发生，其频率只描述该组构形。四顶点全部 64 张图在四个布局上逐根检验，覆盖固定布局的全部 768 次候选。研究脚本中的直接增秩重算复用了项目的消元器；单根证明核验仅做有理数乘加。我的另一实现用 SymPy 自建雅可比并计算矩阵秩，在 36 个三至六点图（含精确共线、偶然重合）上核对 36 个基准秩、175 个增量，全部一致。证书回答瞬时速度问题。刚度、载荷、有限转动与材料容差另需建模。

**V3 缺陷。** 随机种子 51，九点，横纵坐标各由两个正的 300 位整数相除。已有杆连接编号相差一或二的点，共 15 根；候选连接 0 和 8。合法输入能产生比输入长得多的行组合系数。原版生成 CLI 退出 2，错误为 `Exceeds the limit (4300 digits) for integer string conversion`。临时在单个旧进程解除该限制后生成同一份报告，原版核验器默认配置又在 4,787 位数值处退出 2。原版 `hinge.py` SHA-256 为 `851dd5c142262a18c852d3eb263fb1ca5b6ea91607ec173eb8d2a8ae44233633`，`verify_braces.py` 为 `1f27ab2073c3025e92ec66b99927f89cbbd6221943953502ab569cde0eccb787`。已交批次负责人修复生成与读回两端。

**修正复验。** 原始输入已保存为 `examples/long-certificate.json`。在 Python 默认整数打印保护 4,300 位下重新生成，15 项行组合的最长整数分量为 4,791 位。输出与原版解除限制后生成的参考文件逐字节相同。独立 CLI 打印“逐项通过 1 份撑杆坐标秩证书。”。把第一项权重改为字符串 0 再核验，命令以 2 退出并指明边 0–8 的线性组合失效。保存读取问题已关闭。原有 768 次加撑实验完整汇总也重放一致。

```sh
python -B hinge.py examples/long-certificate.json --json > /tmp/hinge-methods-proof.json
python -B verify_braces.py /tmp/hinge-methods-proof.json
python -B brace_study.py > /tmp/hinge-methods-braces.json
cmp /tmp/hinge-methods-braces.json evidence/brace-study.json
```

## 受审文件 SHA-256

```text
39923b6f3c630f3c24da32c6c5c6aa0d2c0603fc4091ea24c93a2619133e5f3e  hinge.py
d0bf3c5d7bd7f745191598b41b897609c12a6ad3b99b9450387ea7516656aff3  rigidity.py
f357bfbacbc119c5a634d74bda982808032484462a0a957a49c8894c302addd1  verify_braces.py
aa24b54cba26ef011fc96482904f87535d3b246cc07cb031209a1a602a7f5425  brace_study.py
93bc712713d61586f4251d98295c91d7c44e0165e36418c2a40bb5af69ba7cb0  study.py
a966f2bf2af9611bfe5c92ed5558cd0ea3780432ca7e852e0014f38195043296  examples/long-certificate.json
61aa65dadbf3797706141ede0a14c3e2da0fb32e8a80410725289c073eb18cc3  evidence/brace-study.json
```

## 附加探针

以下各段可分别保存为临时 Python 文件，在项目根目录用 `PYTHONPATH=. python -B /path/to/probe.py` 运行。原始输出中的比较均由断言执行。

<details><summary>核验程序1</summary>

```python
from itertools import combinations
from fractions import Fraction as F
from random import Random
from collections import Counter
from sympy import Matrix
from hinge import analyze
rng=Random(1487);stats=Counter()
def jac(points,edges):
    n=len(points)
    mat=[]
    for i,j in edges:
        v=[0]*(2*n)
        for a in (0,1):
            d=points[i][a]-points[j][a]
            v[i*2+a]=d; v[j*2+a]=-d
        mat.append(v)
    return Matrix(mat)
for _ in range(36):
    n=rng.randint(3,6)
    points=[(rng.randint(-3,3),rng.randint(-3,3)) for i in range(n)]
    e=list(combinations(range(n),2)); rng.shuffle(e)
    k=rng.randrange(len(e)); bars=e[:k]; opts=e[k:]
    if _%3==0: points=[(x,2*x+1) for x,y in points]
    model=dict(vertices={str(i):list(v) for i,v in enumerate(points)},bars=[list(map(str,z)) for z in bars],candidates=[list(map(str,z)) for z in opts])
    s=analyze(model)['original']
    rank=jac(points,bars).rank()
    assert s['realized_rank']==rank
    for edge,o in zip(opts,s['brace_options']):
        assert o['realized_gain']==jac(points,bars+[edge]).rank()-rank
        stats['brace_gains']+=1
    stats['base_ranks']+=1
print(dict(stats))
```

</details>

```text
{'brace_gains': 175, 'base_ranks': 36}
```
