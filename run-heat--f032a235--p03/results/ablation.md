# 无过滤器网格的次要消融

每个百分数为 20 个种子内相对变化的平均。方向按每个种子单独比较，同一个种子的两次回放共享操作和种子。

| 负载 | 从基线到比较方案 | 指标 | 配对变化 | 成本下降 / 持平 / 上升 |
| --- | --- | --- | ---: | ---: |
| monotone | overlap → cold | wa | +0.00% | 0 / 20 / 0 |
| monotone | overlap → cold | miss_p95 | +0.00% | 0 / 20 / 0 |
| monotone | cold → heat | wa | +0.00% | 0 / 20 / 0 |
| monotone | cold → heat | miss_p95 | +0.00% | 0 / 20 / 0 |
| monotone | overlap → heat | wa | +0.00% | 0 / 20 / 0 |
| monotone | overlap → heat | miss_p95 | +0.00% | 0 / 20 / 0 |
| uniform | overlap → cold | wa | +19.52% | 0 / 0 / 20 |
| uniform | overlap → cold | miss_p95 | -7.14% | 10 / 10 / 0 |
| uniform | cold → heat | wa | -6.16% | 17 / 1 / 2 |
| uniform | cold → heat | miss_p95 | +5.83% | 0 / 13 / 7 |
| uniform | overlap → heat | wa | +11.58% | 0 / 0 / 20 |
| uniform | overlap → heat | miss_p95 | -2.14% | 3 / 17 / 0 |
| drift | overlap → cold | wa | +4.18% | 4 / 0 / 16 |
| drift | overlap → cold | miss_p95 | -48.45% | 20 / 0 / 0 |
| drift | cold → heat | wa | -0.36% | 9 / 0 / 11 |
| drift | cold → heat | miss_p95 | +12.08% | 1 / 11 / 8 |
| drift | overlap → heat | wa | +3.71% | 1 / 0 / 19 |
| drift | overlap → heat | miss_p95 | -42.98% | 20 / 0 / 0 |
