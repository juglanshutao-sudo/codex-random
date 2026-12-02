# flux-depth · 独立评审 B

被审版本为批次 20261201-d389ba24 的冻结提交 `74822316803e9bf0807d4fc2195f5d47863d6798`。评审者 /root/review_b 未参与实现。以下命令在项目目录下执行，采用 Linux、CPython 3.12.14；证据和试验产物分别在 evidence 与独立临时目录。项目顶层 Python 文件按名排序、串联文件名、NUL 与原始内容后的 SHA-256 为 `43453f605271c5b72ff4b991cc4343af21c8117e9e95d9df32b44e9b62e501a5`。

## 主实验与方法审计

有限体积、后向欧拉、远端定温生成三个波形的温升，估计端使用半无限体卷积，观测时刻与分段平均真值分开。检查调用链：同一格三方法共用温升、同一次噪声与同一矩阵。LS 的机器秩截断、TSVD 的残差择秩和 Tikhonov 的偏差原则均未使用真热流调参。跨格复用 12 个标准化噪声种子，适宜成对比较，结果只覆盖这些合成情形。物性、噪声标准差和探头几何均为已知输入。

运行 `OPENBLAS_NUM_THREADS=1 python -B -m unittest -v`（4/4），再执行 `OPENBLAS_NUM_THREADS=1 MPLCONFIGDIR=/tmp/b-mpl python -B experiment.py --out /tmp/b-p02`。四张 CSV、结论 JSON 和图片均与 evidence 逐字节相同。H1 达 17/18 格，H2 深埋窄脉冲误差中位数 0.960996。LS 在浅埋低噪脉冲格仍胜出。当前声明的 H1/H2 有证据支持。

## 未完成的协议项目

`PROTOCOL.md` 明订探头深度误设的另项检查，`STAGES.md` 仍标为待开展。真埋深为 1.5 mm，改以 1、1.5、2 mm 反演，窄脉冲、0.01 K、12 次岭估计的相对 L2 误差中位数为 0.577652、0.472068、0.453752。有方向的模型偏差在这个合成例子中甚至降低误差，不能以“深度误差一定增加误差”取代补充实验。建议输出每次误差、预设或事后分界、样本与模型限制。

```python
import numpy as np
from physics import N, simulate, Inversion, observation_matrix
q, temp = simulate('pulse', (.0015,))
for depth in (.001, .0015, .002):
    model = Inversion(observation_matrix(depth))
    errs = []
    for seed in range(12):
        data = temp[0] + .01 * np.random.default_rng(seed).normal(size=N)
        fit = model.solve(data, .01)['ridge'].flux
        errs.append(np.linalg.norm(q-fit) / np.linalg.norm(q))
    print(depth, np.median(errs))
```

需补交误设实验并独立复验。
