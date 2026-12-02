# P02 Flux Depth 独立评审 C

被审版本 V1，冻结提交 `3514cfd02ef8c3b0f301d90022ed77d75adcca0b`，批次 20261201-d389ba24。评审任务 `/root/review_c`，未参与实现或修正。Linux、CPython 3.12.14。在冻结交接时复制项目至临时目录，命令从项目副本根目录执行。

审阅 PROTOCOL.md、STAGES.md、physics.py 和 experiment.py，复核正向网格、逆算子、各方法和原始表。NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8。

```sh
OPENBLAS_NUM_THREADS=1 python -B -m unittest -v
MPLCONFIGDIR=/tmp/reviewc/mpl OPENBLAS_NUM_THREADS=1 python -B experiment.py --out /tmp/reviewc/p02
for f in /tmp/reviewc/p02/*; do cmp "$f" "evidence/${f##*/}"; done
```

四个单测通过。648 行方法结果和其余输出（四份 CSV、一幅 PNG、一份 JSON）与交付逐字节一致。岭相对 LS 在 18 格中赢 17 格，深层高噪窄脉冲岭误差中位数 0.960995911。浅层低噪窄脉冲构成真实反例，LS 误差低于岭。恒热流校核随网格细化的最大误差为 0.0031973、0.0020209、0.0012157 K。

**缺项及敏感性。** PROTOCOL 的方法比较条目承诺另查探头深度误设。STAGES 的 V1 记录将其列为待做，experiment.py 的每格用相同深度生成和拟合，V1 输出不含该实验。独立保持真埋深 0.5 mm、同一窄脉冲、12 组配对种子及 0.01 K 噪声，只改变逆算子深度得到以下反例。

| 假定埋深 | 岭相对 L2 误差中位数 |
| --- | ---: |
| 0.5 mm | 0.3087267 |
| 1.5 mm | 0.7215559 |
| 4 mm | 6.9672435 |

```python
import numpy as np
from physics import Inversion, observation_matrix, simulate
q, (t,) = simulate("pulse", [0.0005])
for d in (0.0005, 0.0015, 0.004):
    inv = Inversion(observation_matrix(d))
    ys = [t+0.01*np.random.default_rng(i).standard_normal(60) for i in range(12)]
    print(d, np.median([np.linalg.norm(inv.solve(y,0.01)['ridge'].flux-q)
                        /np.linalg.norm(q) for y in ys]))
```

两项主假设在协议演算范围内成立。建议 /root/p02 将预先承诺的错配对照、可复跑数据或脚本及解释纳入交付，独审再核实；V1 尚有此项待关闭。实验不支持实物探头在未知埋深条件下同等有效。 [冻结方案](../PROTOCOL.md)
