# P03 独立复现评审

独立评审丙（实际 task ID `/root/science_repro`，未参与该项目实现），2026-12-01 UTC。审查范围为冻结的 V1，commit `08c59dc8ac931df815b3ba396a6ce5bfbf0a56ce`，项目 tree `ec6ce3ed54dabfefb75a5744f079cde9b63a310f`。快照同级 diff.patch 的 SHA-256 为 `a0d637da390279b59364f0ea349b95417d487388777ccafdbd93641f886fe441`。

运行环境为 Linux x86_64、CPython 3.12.14，NumPy 2.3.5、SciPy 1.17.0。下列命令从 `/workspace/intake-deda/snapshots/P03/08c59dc8ac93/mesh-order-budget--deda--p03` 运行，以 `dest=/tmp/independent-deda/p03` 保存独立输出，并设置 `PYTHONDONTWRITEBYTECODE=1`。

## 实跑与原始数据

```sh
python mesh.py check
python mesh.py demo --save-orders --out "$dest/demo"
python mesh.py case --shape 8x128 --label shuffled --seed 23 --rounds 9 --save-orders --out "$dest/strip"
python mesh.py case --shape 257 --star --label natural --out "$dest/star"
python mesh.py full --out "$dest/full"
python report.py "$dest/full"
```

check 输出 `PASS path, isolate, disconnected graph, permutations, reversal, centered star ((8, 44), (15, 16))`。各入口分别产生 2、1、1、65 个案例。以形状、图种、编号、种子、方法、n、nnz、带宽、轮廓九列比较，新产出的 195 行全部与 evidence/full/metrics.csv 一致。

对两份 timings.csv 分别以图形、编号、种子、方法、轮次为键，按 elapsed_ns/repeats 重算耗时，和同一轮的 input 配对。原始、重跑各 1,365 条计时，195/195 个汇总的中位数、配对差中位数、正差轮数及回本调用数全部复算一致。每轮都正才取 ceil(setup_ns / 配对差中位数)。

| 网格 | 半带宽 RCM/原序 | 下轮廓 RCM/原序 |
|---|---:|---:|
|32×32|0.0316|0.0646|
|96×96|0.0105|0.0211|
|8×128|0.0089|0.0259|
|16×576|0.0018|0.0055|
|10×10×10|0.0810|0.1595|
|21×21×21|0.0370|0.0723|

各比值是五个种子的配对中位数。与度序比较，各组两个指标也低于 H1 的 0.5 阈值，最大的比值为 0.2281。两类居中星图的半带宽分别从 8 升至 15、128 升至 255，下轮廓从 44 降至 16、8384 降至 256。大网格重跑中原序与 RCM 的单次耗时中位数为 2237.9、1321.1 微秒。RCM 准备 86.6 ms，正收益 7/7 轮，首次回本 92 次。原存档 87.5 ms 和 112 次与此同量级。度序本次仅 3/7 轮正收益。

## 独立反例

```python
import numpy as np
from scipy.sparse import csr_matrix
from mesh import ordering, permute, metrics
a = csr_matrix(np.ones((8, 8)) - np.eye(8))
for method in ('input', 'degree', 'rcm'):
    print(method, metrics(permute(a, ordering(a, method))))
```

八点完全图给出 input (7,28)、degree (7,28)、rcm (7,28)。任意重编号后首尾必相邻，每行都连接第 0 列或本身即第 0 行，下轮廓因此为 0+…+7。这个平台期案例说明结构改进取决于图的拓扑。

**判断**　支持 H1 在指定的六个打乱网格单元成立，支持居中星图 H2。92 与 112 的差异符合共享 Linux 主机上的计时波动；一次准备、热缓存及复用向量坐标是回本测量的条件。
