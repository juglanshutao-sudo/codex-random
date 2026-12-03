# V3 独立复验 · 量纲变化与两条子空间界

冻结提交 `6ab0998ce5c49115db50f317101864754b18dbaf`，评审人 `/root/research_replication`，Linux x86_64、Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8。独立副本根目录为 `/tmp/c42-final-independent.rxcpyhwl`。以初审报告中的 `git ls-tree` 与 `git cat-file blob` 流程从该提交提取完整目录，工作树仅写本报告。在临时副本中执行下列命令，绘图缓存也指向临时目录。

```sh
export OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg
# 执行本项目初审报告中保留的独立 Python 实验
python - <<'PY'
s = open('reviews/replication-initial.md').read().split("python - <<'PY'\n")[1].split("\nPY\n")[0]
exec(s)
PY
```

## 前次未通过项已关闭

再次运行 s×diag(1,2,4)、第 2–3 轴旋转 30° 的原反例。四组的投影范数均为 0.4999999999999999。

| s | 残差 Frobenius 范数 | 跨谱界 |
|---:|---:|---:|
| 1 | 0.9999999999999996 | 0.4999999999999999 |
| 1e−160 | 9.999999999999997e−161 | 0.49999999999999994 |
| 1e−180 | 9.999999999999998e−181 | 0.4999999999999999 |
| 1e−220 | 1e−220 | 0.4999999999999999 |

四档均达到初审要求。种子 503174 的 500 个一般扰动中，平面法向量与投影范数最大差仍为 6.66e−16。487 个可定义跨谱界全部成立，500 个 Ritz 界全部成立。相同样本中两界都定义时，437 例的 Ritz 界更紧。

```sh
python experiment.py sweep out-scan
diff -qr results/v3/scan out-scan
python figure.py out-scan graph.png
cmp results/v3/figure.png graph.png
python controls.py > controls.json
cmp controls.json results/v3/controls.json
python threshold_checks.py > thresh.json
cmp thresh.json results/v3/threshold-checks.json
python diagnostics.py > bounds.json
cmp bounds.json results/v3/bounds.json
python scale_checks.py > scale.json
diff -u results/v2/scale-checks.json scale.json
```

V3 的 2,268 点网格、28 条阈值结果、图、控制、阈值回代和两界诊断与存档逐字节一致。历史 `results/v2/scale-checks.json` 与 V3 输出有一处结构差异，V3 在重根案例增加 `ritz_residual_fro`、`ritz_separation` 和 `ritz_sin_bound`。移除新键后两个 JSON 完全等值，12 行尺度检查中包括 s=1e−300 的两条控制。

## 新种子的跨单位对照

以种子 729032 生成 256 组带一般对称扰动的谱，分别用 2⁻⁹⁷⁰、2⁻³³⁰、1、2³⁰⁰ 作单位缩放。在单位 1 下独立取 B 最大本征向量与第 3 轴夹角的正弦，验证全部 1,024 个缩放结果。976 个有定义的跨谱界与 1,024 个有定义的 Ritz 界均覆盖实测值（绝对容差 1e−12）；同一矩阵在四档单位下，记录到的两种无量纲界相对差最大值为 0。

```sh
python - <<'PY'
import math,numpy as np
from experiment import analyze
rng=np.random.default_rng(729032)
biggest=0.;defined=[0,0]
for i in range(256):
    a=np.sort(rng.uniform(-3,3,3))
    h=rng.normal(size=(3,3))
    e=.2*(h+h.T)
    normvec=np.linalg.eigh(np.diag(a)+e)[1][:,-1]
    sn=math.hypot(*normvec[:2])
    prev=None
    for pow2 in (-970,-330,0,300):
        q=analyze({'spectrum':np.ldexp(a,pow2).tolist(),'E':np.ldexp(e,pow2).tolist()})['metrics']
        assert abs(sn-q['projector_norm'])<1e-12
        vals=(q['sin_bound'],q['ritz_sin_bound'])
        if prev is not None:
            for u,v in zip(vals,prev):
                if u is None or v is None: assert u==v
                else: biggest=max(biggest,abs(u-v)/max(1.,abs(v)))
        for j,v in enumerate(vals):
            if v is not None:
                assert sn<=v+1e-12
                defined[j]+=1
        prev=vals
print(defined,biggest)
PY
```

**复验通过。** 前次已报告的零上界错误修复。两种上界都依赖各自的正分隔和分辨掩码，给定算例覆盖 double 正常数范围与文档声明的测试尺度。归档中的 V2 文件保留历史字段结构。

## V4 共同平移与近重根的独立证书复验 · 通过

冻结提交 `015b7702cc80a990a088e11b5c7aac467adf7a88`。从该提交的 Git 对象另行提取至 `/tmp/c42-v4ind.xxeifds7`，环境同上，所有命令设 `OPENBLAS_NUM_THREADS=1`。 高精度一般矩阵对照使用 mpmath 1.3.0。复跑 `python shift_checks.py --general > shiftv4.json` 和 `cmp shiftv4.json results/v4/shift-checks.json`，27 个块对照与 144 个一般矩阵证据逐字节一致。全部 137 个已分辨平面获得独立证书，135 个跨谱界与 137 个 Ritz 界覆盖 90 位精度参考值。以 `python experiment.py sweep scanv4`、`python scale_checks.py`、`python diagnostics.py` 生成的扫描目录和对应数值 JSON 与 V4 归档一致。

对已存 binary64 矩阵按 2×2 块的半角公式复核，结果如下。

| 正平移 1，设计转角 70° | 高精度真实正弦 | 独立证书 | 发出的跨谱界 | 发出的 Ritz 界 |
|---|---:|---:|---:|---:|
| δ=10⁻¹⁴ | .939207660045649729… | .9392076600456499 | .9392094979368827 | 空 |
| δ=10⁻¹² | .939680269586983941… | .9396802695869841 | .9396802696963086 | 2.7471687529999342 |

再以种子 729401 对两种平移符号、三个二进制单位及五个以基准浮点步长计的谱隙相互组合，每组合生成八个完全三维的扰动。对实际存储的 B 用 110 位 mpmath 单独求解。240 项中 177 项平面通过分辨门限：177 个证书、158 个跨谱界、149 个 Ritz 界的有值项均逐一大于或等于高精度真实正弦，核对不附加浮点容差。几何投影与高精度参考的最大绝对差为 1.3322676295501878e−15。

```sh
python - <<'PY'
import numpy as np,mpmath as mp
from experiment import analyze
mp.mp.dps=110
rng=np.random.default_rng(729401)
keys=('certificate_sin_upper','sin_bound','ritz_sin_bound')
tall=[0,0,0];resolved=0;largest=0.
for sign in (-1,1):
 for units in (-780,11,223):
  for mult in (16,40,80,192,1024):
   for j in range(8):
    offset=np.ldexp(float(sign),units)
    gap=np.ldexp(float(mult),units-52)
    ev=[offset,offset+gap,offset+2*gap]
    g=rng.normal(size=(3,3)); e=gap*.38*(g+g.T)
    r=analyze({'spectrum':ev,'E':e.tolist()});m=r['metrics']
    if not m['plane_resolved']: continue
    resolved+=1
    # High-precision diagonalization of the stored matrix, subtracting the common offset.
    B=mp.matrix(r['B']); ident=mp.eye(3)
    _,v=mp.eigsy((B-mp.mpf(offset)*ident)/mp.mpf(gap))
    truth=mp.sqrt(v[0,2]**2+v[1,2]**2)
    largest=max(largest,abs(float(truth)-m['projector_norm']))
    for i,k in enumerate(keys):
      if m[k] is not None:
        assert mp.mpf(m[k])>=truth
        tall[i]+=1
print('total',240,'resolved',resolved,'certificate/cross/Ritz',tall,'maxdiff',largest)
PY
```

复跑初审 10⁻¹⁸⁰ 与 10⁻²²⁰ 的单位反例，跨谱界现为 .5 与 .5000000000000001；原 500 个一般扰动依然发出 487 个跨谱界。上轮另一组 256×4 个单位试验两类有值界数依然为 976/1,024 和 1,024/1,024，各单位间的相对差实测为零。**V4 已修复共同平移近重根的低估反例，复验通过。** 检验约束实际存储的矩阵，分隔不足会保留空值。
