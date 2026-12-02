# P03 独立方法终审

2026-12-01 UTC。任务 `/root/science_methods`，独立研究评审乙，未参加项目实现。V3 冻结提交 `78e55c17e387478303d97ecc6b2e18792e587339`，仓库树 `a1f9a50e1e2ba0a291eef3d0868ea1a301b1a161`。快照 diff.patch 的 SHA-256 为 `9a4ec20d26afadc3d30dffc9ab6ec5e4dac4294663970bfec4043f17393215ef`。运行环境为 Python 3.12.14。

通过，关闭 P03-M1。V1 的尺寸与种子重标反例在 V3 返回 2，标准输出为空。既有 15 项结构检查和 195 行历史回本统计仍通过。另运行项目 test_report.py，冻结表和变异表两项测试均通过（Ran 2 tests，OK）。

V3 的固定向量和连续矩阵乘分开测。独立使用含负非对角元的小型非循环排列与初始向量，对 2、3、8、16 步的两种工作负载逐一比对稠密矩阵幂，8 次都精确相等。对冻结的 42 个块和新跑的下限尺寸 2×2、上限步数 16 的 18 个块，分别重算配对节时中位数、同号块数及回本阈值，结果全部吻合。注册身份验证仅证明输入行覆盖设计。计时仍为指定实现、向量在新坐标中复用的热测，回本值依机器、共享负载和单次准备时间而变。

## 从 V1 重放原挑战

在上述提交的项目目录运行 [V1 方法评审](methods.md) 中第一段完整 shell 命令。执行本次复验时使用的等价命令及实际输出如下。

```sh
PYTHONPATH=. python -B /tmp/deda-methods/P03.py
```

```text
15 independent edge-coordinate checks, 195 paired amortization calculations passed
exit 2
```

## V3 独立样例

同样在项目目录执行，完整命令、输入及观察如下。

```sh
PYTHONPATH=. python -B - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory
from statistics import median
from itertools import product
import csv,math,subprocess,sys
import numpy as np
from scipy.sparse import csr_matrix
from workload import multiply
mat=np.array([[3,-1,-1],[-1,2,0],[-1,0,2]]); v=np.array([0.,2.,-3.]); p=[2,0,1]
for n in (2,3,8,16):
    for kind in ('fixed','chain'):
        ref=np.linalg.matrix_power(mat,n if kind=='chain' else 1)@v
        assert np.array_equal(multiply(csr_matrix(mat[p][:,p]),v[p],n,kind),ref[p])
def check(d):
    raw=list(csv.DictReader(open(d/'blocks.csv'))); summary=list(csv.DictReader(open(d/'summary.csv')))
    for rec in summary:
        blocks=sorted({int(r['block']) for r in raw})
        def t(i,m):
            (r,)=[r for r in raw if int(r['block'])==i and r['method']==m and r['workload']==rec['workload']]
            return int(r['elapsed_ns'])/int(r['steps'])
        diff=[t(i,'input')-t(i,rec['method']) for i in blocks]
        assert float(rec['paired_saving_ns'])==median(diff)
        assert int(rec['positive_blocks'])==sum(x>0 for x in diff)
        assert rec['break_even_calls']==(str(math.ceil(int(rec['setup_ns'])/median(diff))) if min(diff)>0 else '')
    return len(raw)
with TemporaryDirectory() as root:
    target=Path(root)/'run'
    subprocess.run([sys.executable,'-B','workload.py','--side','2','--steps','16','--rounds','3','--seed','394','--out',str(target)],check=True,capture_output=True)
    print('dense power checks 8; independently reaggregated frozen and fresh blocks',check(Path('evidence/workload')),check(target))
PY
```

```text
dense power checks 8; independently reaggregated frozen and fresh blocks 42 18
```
