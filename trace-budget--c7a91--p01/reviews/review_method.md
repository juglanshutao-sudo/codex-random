# P01 独立方法评审

任务 `/root/review_method`，批次 `20261202-c7a91-P01`，审查提交 `3eae1b1edbdb47b8f86237b69e46b7c8ce402545`。以下检查在与指定提交逐文件无差异的临时副本中完成。

检阅 `docs/preregistration.json`、`trace_study.py`、`run.py`、`evidence/main/{trials.csv,summary.json}` 和对角实验。两法按输入向量列计费。Hutch++ 的 AS、AQ、投影残差各用 16 列。基线共享独立的 S、G，并加入独立的 E。逐行重采样保留矩阵和两法配对。该方法与 Meyer 等的三等份算法一致。[论文](https://arxiv.org/abs/2010.09649)

独立解析检查给出基线真值。写 P=UUᵀ，有 EΣPᵢᵢ²=r(r+2)/(d+2)。固定矩阵时，随机符号二次型的方差是非对角元素平方和的两倍。m 次查询的理论相对 RMSE 为 s√[2r(d−r)/((d+2)m)]/(d+rs)。六个强度上，测量相对 RMSE 除以理论值均为 1.00528765。共享矩阵与探针导致六个比值相关。`python -m unittest -v` 通过 5 项。`python verify.py` 输出 “Matched 3072 rows, 6 summaries and endpoint decisions (timings excluded).” 支持结论限于预定矩阵族、方向与预算。

## 修复与复测

已加载 NumPy 的进程可以违反冻结的线程数。以下独立诊断：

```sh
OPENBLAS_NUM_THREADS=3 python - <<'PY'
import os, numpy as np
np.eye(10) @ np.eye(10)
import run
from threadpoolctl import threadpool_info
args = run.parse(['--out', '/tmp/trace-unused-output'])
print(os.environ['OPENBLAS_NUM_THREADS'],
      [(v['internal_api'], v['num_threads']) for v in threadpool_info()],
      run.registered(args))
PY
```

输出 `1 [('openblas', 3)] True`。`trace_study.py` 改写环境字符串，真实线程池仍有三线程。`registered()` 还遗漏冻结的 NumPy 版本。这影响嵌入调用的运行时间与注册资格。修复时在计算范围内执行并核验真实线程限制，在注册判定中比对冻结条件，或将偏离的运行标记为探索性。复测已加载三线程、版本偏离与默认 3,072 行回放。
