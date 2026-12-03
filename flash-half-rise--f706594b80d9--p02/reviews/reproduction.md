# 闪射半升温 · V1 独立复现

独立评审任务为复现与反例，评审人 `/root/repro_review`。批次 `20261202-f706594b80d9`，V1 冻结提交 `b065595fc3b5bc21707e6c9d6e767fda7ff8cb31`。在运行前将四个课题的 84 个受版本控制文件逐一按 Git blob 算法计算 SHA-1，与 `git ls-tree -r` 的记录核对，并在 `/tmp` 中运行核对过的副本。以下命令均在本课题的独立副本目录执行。Linux，CPython 3.12.14。 NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8。

## 注册实验及新种子

```sh
export OPENBLAS_NUM_THREADS=1 MPLCONFIGDIR=/tmp/f706-review-mpl
python flash.py --out replay-demo
cmp replay-demo/estimates.json example/estimates.json
cmp replay-demo/curve.csv example/curve.csv
python study.py --out replay
cmp replay/trials.csv evidence/trials.csv
cmp replay/groups.csv evidence/groups.csv
```
样例三法为 7.916545681、9.869941812、10.007761706 mm²/s。默认温度记录、估计 JSON、3072 行估计和 96 组汇总均逐字节一致。复算原始记录，并用保留种子 80–111 检查精细采样、无时钟偏移的相邻阈值。

| 脉宽/t* | 种子 | 起点法平均误差 % | 绝对误差 p95 % | 超过 5% |
|---:|---|---:|---:|---:|
| 0.10 | 0–31 | −4.801782 | 5.147003 | 8/32 |
| 0.10 | 80–111 | −4.788804 | 5.151995 | 7/32 |
| 0.125 | 0–31 | −5.943835 | 6.240946 | 32/32 |
| 0.125 | 80–111 | −5.933035 | 6.208684 | 32/32 |

```sh
python - <<'PY'
import numpy as np, csv
from flash import record
from inverse import FO_HALF, estimates
u=FO_HALF/10
print('sample guard case',repr(u*12/19999.5))
for w in (.10,.125):
    t,c,_=record(1,10,w*u,.05*u,0,0,0)
    for first in (0,80):
        val=[]
        for s in range(first,first+32):
            y=c+np.random.default_rng(s).normal(0,.002,len(t))
            val.append((estimates(t,y,1,w*u)['onset']/10-1)*100)
        print(w,first,np.mean(val),np.percentile(np.abs(val),95),int((np.abs(val)>5).sum()))
PY
```

## 采样长度边界

在文档明确的最多 20000 个样本边界，`sample=8.328208205205129e-06` 秒生成了 20002 个样本，超出受支持上限。实数时长除以步长忽略了两侧整点向上取整和闭区间末端。建议 P02 实现作者在分配前以实际网格点数判限并覆盖 20000 恰好通过、20001 拒绝的情况。状态为 V1 待修复及复验。无噪声、脉宽 0.125t* 时把触发从零改为 +0.6t*，卷积估计从 10.00179 降为 6.43737；改为 −0.6t* 升为 20.79223 mm²/s，支持已知脉宽仍需可靠时钟的限制。

```sh
python - <<'PY'
import numpy as np
from flash import record
from inverse import FO_HALF, estimates
for width,step,offset in [(0,12/19999.5,0),(.125,.05,0),(.125,.05,.6),(.125,.05,-.6),(30,1,0)]:
    ideal=FO_HALF/10
    t,clean,_=record(1,10,width*ideal,step*ideal,offset*ideal,0,173)
    print(width,step,offset,len(t),estimates(t,clean,1,width*ideal))
PY
```
