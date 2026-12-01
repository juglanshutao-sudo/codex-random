# P02 独立复现与反例审查

评审人为 P05 负责人，未参与 P02 开发。审查对象为快照 a2e229d 的 poisson-bench--4326--p02，使用 Node.js 24.22.3 与 Python 3.12.14。本次只签署实验复现责任。

从快照解包目录执行以下命令。

~~~sh
python3 verify.py
node bench.mjs suite --format checks
~~~

3 个求解器测试通过，CLI 验证中耗尽预算和无效输入返回预期状态。运行重新生成的 11 行终点和 286 行轨迹，逐列通过项目校验。三组 H1 比率为 0.106060606、0.053025577 和 0.026278961。H2 两段阶数均约为 1.979592 和 2.005117。H3 两比值为 11876132.746555 与 0.9860339485。原定中频模态实测 Jacobi 1 扫，SOR 82 扫。

## 独立标尺

另用 Python/SciPy 五点差分矩阵的稀疏直接解作为标尺。下列脚本可复验，运行时把脚本放在快照目录并以该目录为工作路径。它从解析连续源构造右端，使用内部自由度的 Kronecker 和，舍去 Dirichlet 的边界行。不调用项目的模态离散解。

~~~python
import json
import subprocess
import numpy as np
from scipy.sparse import diags, eye, kron
from scipy.sparse.linalg import spsolve

for nx, ny in [(12, 8), (24, 16), (48, 32), (7, 25)]:
    x = np.linspace(0, 1.5, nx + 1)[1:-1]
    y = np.linspace(0, 1, ny + 1)[1:-1]
    X, Y = np.meshgrid(x, y)
    def phi(p, q):
        return np.sin(p*np.pi*X/1.5) * np.sin(q*np.pi*Y)
    u = phi(1, 1) + .2*phi(3, 2)
    rhs = np.pi**2 * ((1/1.5**2 + 1)*phi(1, 1) + .2*(9/1.5**2 + 4)*phi(3, 2))
    def lap(n, h):
        return diags([-1., 2., -1.], [-1, 0, 1], shape=(n, n)) / h**2
    A = (kron(eye(ny-1), lap(nx-1, 1.5/nx)) + kron(lap(ny-1, 1/ny), eye(nx-1))).tocsc()
    grid = max(abs(spsolve(A, rhs.ravel()) - u.ravel()))
    out = subprocess.check_output(["node", "bench.mjs", "run", "--grid", f"{nx}x{ny}"])
    measured = json.loads(out)["result"]["gridError"]
    print(nx, ny, grid, abs(measured-grid))
    assert abs(measured-grid) < 1e-12
~~~

| 区间数 | 独立空间误差 | 与项目结果的绝对差 |
| --- | ---: | ---: |
| 12×8 | 0.018184863782 | 0 |
| 24×16 | 0.004610982285 | 2.00e−15 |
| 48×32 | 0.001148663985 | 2.22e−15 |
| 7×25 | 0.017297254943 | 1.89e−15 |

## 反例与结论

将 CLI 参数设为 run --grid GRID --field midband --method METHOD，在 4×8、18×30、32×4 上分别运行 jacobi 和 sor。三组 Jacobi 均 1 扫达到容差，终残差分别为 1.62e−16、3.88e−15、2.54e−15。SOR 分别需 28、111、72 扫。这限制了对 H1 的推广，与 README 限定的制造解和网格相符。

此快照的复现通过。计算的硬件耗时、其他边界和源项未作外推。未发现需要更正的原始数值或误导性的普遍结论。
