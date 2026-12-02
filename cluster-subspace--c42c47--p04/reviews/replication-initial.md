# 初审 · 子空间扰动界的换单位反例

在 Linux x86_64、Python 3.12.14 上，以 /root/research_replication 身份从 `a9b4dc391091ad687d845d48fda7cfa3f146d5f5` 的 Git 对象逐文件提取 cluster-subspace--c42c47--p04 至新建临时目录。设置 `OPENBLAS_NUM_THREADS=1`。数值环境为 NumPy 2.3.5、SciPy 1.17.0，绘图使用 Matplotlib 3.10.8。以下是可在仓库根执行的取样命令，此后所有命令均在临时副本运行。

```sh
repo=$PWD
project=cluster-subspace--c42c47--p04
rev=a9b4dc391091ad687d845d48fda7cfa3f146d5f5
trial=$(mktemp -d)
git ls-tree -r "$rev" -- "$project" | while read -r mode kind oid file; do
    mkdir -p "$trial/$(dirname "$file")"
    git -C "$repo" cat-file blob "$oid" > "$trial/$file"
done
cd "$trial/$project"
export OPENBLAS_NUM_THREADS=1 MPLCONFIGDIR="$trial/mpl" MPLBACKEND=Agg
```

## 冻结扫描复现

```sh
python experiment.py sweep rerun
diff -qr rerun results/scan
python controls.py
```

2,268 个网格点、28 个超限区间以及环境汇总逐字节相同。恒等式最大误差 9.992007221626409e−16；扫描内未遇到被掩码的平面。在非对称 E 的输入中 CLI 退出码 2 并给出 `E must be symmetric`。额外 500 组不同于扫描族的对称三阶扰动，允许对角项及三个互耦项均变化，用 B 的最高特征向量投影到 A 的最低平面核对。最大差 6.66e−16，分离为正的 487 例均满足残差上界（浮点容差 1e−12）。

## 必须修正的数值反例

对角基准取 s×diag(1,2,4)，其第二和第三轴旋转 30° 得到 B。已知平面主角 30°、sin θ=0.5，理论残差范数为 s、分母为 2s，所有量都在 double 的正常数范围内。正常命令行接受 s=1e−180 并以退出码 0 写出 `sin_bound=0`，与同时报告的投影范数互相矛盾。s=1e−160 时已经低估约 2.78e−6。

| s | 主角（度） | 代回 A 的残差范数 | 分母 | 报告上界 | 投影差 |
|---:|---:|---:|---:|---:|---:|
| 1 | 30 | 0.9999999999999996 | 1.9999999999999996 | 0.4999999999999999 | 0.4999999999999999 |
| 1e−160 | 30 | 9.99994433575849e−161 | 2.0000000000000003e−160 | 0.4999972167879244 | 0.4999999999999999 |
| 1e−180 | 30 | 0 | 2e−180 | 0 | 0.5000000000000001 |
| 1e−220 | 30 | 0 | 2.0000000000000004e−220 | 0 | 0.5000000000000001 |

```sh
echo '{"spectrum":[1e-180,2e-180,4e-180],"rotation":{"plane":"23","degrees":30}}' > tiny.json
python experiment.py case tiny.json
```

```sh
python - <<'PY'
import math,numpy as np
from experiment import analyze
for scale in (1.,1e-160,1e-180,1e-220):
    c={'spectrum':[s*scale for s in (1,2,4)],'rotation':{'plane':'23','degrees':30}}
    r=analyze(c)['metrics']
    print(scale,r['plane_deg'],r['base_residual_fro'],r['separation'],r['sin_bound'],r['projector_norm'])
rng=np.random.default_rng(503174)
maxerr=0
valid=0
for trial in range(500):
    a=np.diag(np.sort(rng.normal(size=3)))
    g=rng.normal(size=(3,3))
    e=.08*(g+g.T)
    b=a+e
    # The largest root of each nearly arbitrary signed pencil defines a plane normal.
    normal=np.linalg.eigh(b)[1][:,-1]
    expected=np.linalg.norm(normal[:2])
    m=analyze({'spectrum':a.diagonal().tolist(),'E':e.tolist()})['metrics']
    maxerr=max(maxerr,abs(expected-m['projector_norm']))
    if m['sin_bound'] is not None:
        assert expected<=m['sin_bound']+1e-12
        valid+=1
print('random normal checks',500,'max diff',maxerr,'defined bounds',valid)
PY
```

## 判断和验收

默认尺度的扫描可复现。当前不能认可自定义输入的残差上界。Frobenius 范数计算时先对残差元素平方，约 1e−180 的元素平方后被舍入为零。建议 V2 用带缩放范数（如 `math.hypot(*residual.ravel())`）计算一次残差范数，在结果和上界中复用。验收应包括四档 s，残差范数与 s 相对误差 <1e−12，上界与 0.5 相差 <1e−12，所有 487 个原可计算的一般扰动界仍成立。ScaLAPACK 的间隙与精度尺度区分、Bindel 的残差/谱间隙上界以及 SciPy 的主角数值分别覆盖三个不同量；仅通过投影恒等式不足以发现此处量纲缩放错误。
