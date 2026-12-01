# P12 UnifyTrace 独立产品审查

评审人 `/root/p15`，未修改 P12 实现或作者测试。环境为 Linux、CPython 3.12.14，2026-12-01。通过 Git archive 在独立临时目录读取 V1 `ac87d6e` 和含验证器的 `b77bbdf`；V2、V3 复核前分别复制四个源文件，并核对作者证据中的 SHA256。V2 的 solver/verifier 短摘要为 `bc09ca85/28c2194a`；V3 为 `b5b9d5f4/a5c022cf`，完整摘要见[作者最终清单](../../../../unify-trace--5abd1a--p12/evidence/v3.sha256)。

## 核心使用

- 从 stdin 输入 `?x=pair(?y,?z)`、`?y=?z`、`?t=f(?x)` 三个方程。独立展开输出 DAG，期望并得到 `?x ↦ pair(?z,?z)`、`?y ↦ ?z` 和 `?t ↦ f(pair(?z,?z))`，自由参数保留。
- 二步间接 occurs `?x=?y / ?y=g(f(?x))`、右端变量 occurs `g(f(?x))=?x`、同名不同元数 `node(a)=node(a,b)` 及 `f(a,b)=f(a,c)` 四项均以 1 退出；末例的路径是第 2 个子项，对应列 5 和 12。
- 缺少必需文件参数、文件路径不存在、输入 `f(a,)=a` 均以 2 退出，stdout 为空，最后一例定位第 1 行第 5 列。正常解以 0 退出。将真实结果重新写入 JSON 后，单独启动 `verify.py` 检验。

## 缺陷与独立复验

| V1 证据／影响 | 负责人实施的变化 | 复验 |
|---|---|---|
| 对 `f(a,b)=f(a,c)` 的合法证书，把 path 改为 [9999]、列改为 500/501、证人改为源程序中没有的两个构造子，验证器仍接受。导致使用者可能信任错误的诊断位置或内容。 | P12 作者增加独立重放推导，核对实际左右项与位置。 | 在 V2 与 V3 分别独立篡改路径、单侧列、证人、删除必要代换、伪造绑定变量。五项全部被拒。原证书通过。 |
| `g(f(?x))=?x` 的源位置按左右顺序，证人根却从右侧变量开始。 | 证书与解释保持源顺序。 | V2、V3 输出的根依次为 `g`、`?x`，对应列 1、10，且新证书通过。 |
| 五行源中前三行完全无关，后两行为 `?x=pair(a,?y)`、`?x=pair(b,?y)`；V1/V2 的 core_lines 包含 [1,2,3,4,5]。使用者无法辨别造成冲突的约束。 | V3 缩减为按删除单行检验的极小冲突集，并提供文本讲解。 | `--explain` 只列第 4、5 行的源文本，说明第 4 行绑定 ?x，第 5 行第 1 子项 a 与 b 冲突。证书 [4,5] 通过。把相同文本 CRLF 换成 LF 后，验证拒绝并报告 source digest mismatch。 |

## 有界独立关系核对

用六个项 a、b、?x、?y、f(?x)、f(?y) 枚举两条等式的有序组合，共 1296 组。将 ?x 和 ?y 分别取 a、b 及各自包一至三层 f，得每组 64 种赋值。用直接逐项相等关系筛选所有满足者；再独立解码产品输出，要求 MGU 固定点集合等于满足者集合，冲突时满足者集合为空。结果 396 组输出解，900 组冲突，所有有限赋值均相符。另用真实 CLI 和独立验证器复核成功与失败证书，随附 13 项作者测试在隔离副本全部通过。有界关系枚举用于找反例，普遍最一般性依赖求解算法而非样本数。

从项目目录运行下列独立复现实验，将下方程序保存为 `/tmp/review_p12.py` 后执行 `python3 /tmp/review_p12.py .`。

```python
from itertools import product
import sys
sys.path.insert(0, sys.argv[1])
from unifytrace import run
from verify import check

terms = ['a','b','?x','?y','f(?x)','f(?y)']
def value(t, env):
    if t.startswith('f('): return 'f('+value(t[2:-1],env)+')'
    return env.get(t,t)
ground = ['a','b']
for _ in range(3): ground += ['f('+t+')' for t in ground if t.count('(')==_]
vals = [dict(zip(['?x','?y'],v)) for v in product(ground,repeat=2)]
eqs = list(product(terms,repeat=2))
models = {(a,b):{i for i,e in enumerate(vals) if value(a,e)==value(b,e)} for a,b in eqs}
solved = 0
for e1,e2 in product(eqs,repeat=2):
    s='\n'.join(a+'='+b for a,b in (e1,e2))
    result=run(s)
    check(s,result)
    fit = models[e1] & models[e2]
    if result['status']=='conflict':
        assert not fit,s
        continue
    solved+=1
    got=set()
    for i,env in enumerate(vals):
        resolved=[]
        for row in result['nodes']:
            resolved.append(row['name']+'('+resolved[row['args'][0]]+')' if row['args'] else env.get(row['name'],row['name']))
        if all(env[k]==resolved[v] for k,v in result['bindings'].items()): got.add(i)
    assert fit==got,(s,fit,got)
print(f'{len(eqs)**2} two-equation systems, {len(vals)} ground assignments/system; {solved} solved; exact finite model agreement')

```

最终结论为通过。绑定的 V3 删除了上述三项实际问题；假设范围为有限一阶树、无解释构造子与一阶变量。单行删除极小性允许多个不同冲突集。
