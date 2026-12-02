# P02 独立方法评审

任务 `/root/review_method`，批次 `20261202-c7a91-P02`，审查提交 `3eae1b1edbdb47b8f86237b69e46b7c8ce402545`。以下检查在与指定提交逐文件无差异的临时副本中完成。

检阅 `protocol.json`、`conformal.py`、`study.py`、`verify_core.py` 和 `evidence/study/`。两法共享数据、中心与校准残差。加权法计入测试点的无穷质量，覆盖率和有限率均以全部目标为分母。重采样单位是整个校准块。主实验符合 Tibshirani 等的加权分位方法。[论文](https://arxiv.org/abs/1904.06019)

`python -m unittest -v` 通过 7 项。`python study.py run --out /tmp/c7-method-review/shift-fresh` 重跑默认 1,600 块。`cmp evidence/study/blocks.csv /tmp/c7-method-review/shift-fresh/blocks.csv` 退出 0。δ=1 时加权覆盖率 91.22%、有限率 99.78%，限于已知密度比的生成模型。

## 修复与复测

共同缩放所有权重应保持每个分位数。以下两例在默认 0.9 水平执行：

```python
import numpy as np
from conformal import ordinary, radii
for n, scale in [(9, .001), (19, .01)]:
    s = np.arange(1, n+1)
    print(ordinary(s), radii(s, np.full(n, scale), [scale]))
```

输出依次为普通 9、加权无穷，普通 18、加权 19。浮点累计和与总量乘 0.9 的舍入方向在数学相等时有差别。第一例把有限区间扩大为整条实线，影响有限率。正式无迁移控制使用单位权重，默认块表已逐字节复现。修复须保留首次达到阈值的规则，处理等权归一化或边界精确比较。复测两例、真正刚低于阈值的异权情况、无穷分支及默认全部块。过大的容差会改变真正落在阈值邻域的分位数。
