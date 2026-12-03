# 方法独立终审 · V3

独立方法评审 /root/research_methods，2026-12-03 UTC。实测提交 `6ab0998ce5c49115db50f317101864754b18dbaf`。从冻结项目树导出至 `/tmp/c42-method-final`，以下命令从对应项目副本运行。Linux x86_64，CPython 3.12.14。评审人未参与作品研发。 项目树 `c4678c5cc0ca57008f50dd34af0a986c6aab347d`，NumPy 2.3.5、SciPy 1.17.0。

**结论：极小量纲的初审反例与三维扫描均已通过。新引入的 Ritz 界和门槛求根在受测域内有效；共同大平移下的原始跨谱残差界仍需修正。**

```sh
export OPENBLAS_NUM_THREADS=1
python -B controls.py
python -B scale_checks.py
python -B diagnostics.py
python -B threshold_checks.py
python -B experiment.py sweep ../scan04
for f in ../scan04/*; do cmp "$f" "results/v3/scan/${f##*/}" || exit 1; done
```

用初审的三值谱以 1、1e−160、1e−200、1e−300 为共同尺度直接重跑 case CLI。30° 平面的跨谱界在四例中分别为 .5、.5、.4999999999999997、.5；Ritz 界在 .5773502691896258 的 4e−16 以内。原 Frobenius 范数下溢导致的零上界已消除。对外部重根仍可识别的第一轴保留，第二轴/平面屏蔽正确。

2,268 行稠密扫描与精细临界点文件逐字节相同。5° 时 20 个中间方向的 Brent 根和 4 个解析根回代的最大角误差 3.73035e−14°；4 个无耦合穿越被记录为跨过重根的跳跃。0.01° 和 89° 时各有 24 条已在起点超限、24 条扫描期间未超限。第二条计算路径使用第三法向的三对角求解，与稠密路径独立。随机 500 组上原界 487 个可用、Ritz 界 500 个可用，437 例 Ritz 更紧；单独保留 Ritz 更松的 30° 实例合理。

## 共同平移造成跨谱界低于真角

```sh
python -c 'import json; from pathlib import Path; [Path(f"../shift{e}.json").write_text(json.dumps({"spectrum":[1.,1+10.**-e,1+2*10.**-e],"rotation":{"plane":"23","degrees":70}})) for e in (12,14)]'
python -B experiment.py case ../shift12.json
python -B experiment.py case ../shift14.json
```

| 内外初始谱隙 | 平面可分辨 | 校核投影范数 | 报告的跨谱上界 | 短缺 |
|---|---|---:|---:|---:|
| 约 1e−12 | true | .939680269586984 | .9395958250055518 | .00008444458 |
| 约 1e−14 | true | .9392076600456497 | .9333333333333333 | .00587432671 |

两次均返回 0 并给出数值界，短缺均超过文中 1e−12 的浮点余量。前一例的 ritz_sin_bound=2.7471687529999342，后一例按规则屏蔽 Ritz 界，问题集中于原始 residual。源码 `eiglab.py:54` 直接做 A@V−VΛ，两大数近乎抵消。对同一保存的 A、B 和 NumPy 特征向量，在残差两项同时减去 I 的共同移位，即算 (A−I)V−V(Λ−I)，独立得到上界 .9396802695869837 和 .9392076600456497。建议使用共同移位或带舍入余量的保守显示，并用这两个仍判为可分辨的近重根例验收。当前结果未影响标准 5° 门槛表。
