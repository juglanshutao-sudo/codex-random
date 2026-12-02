# P01 文献与假设终审

独立审稿人 literature。冻结提交 e4c9ef5b554f68e864c5495c625881614935427b。**通过。** 本轮核对原审的文献定位、点估计反例和 V3 统计解释，使用冻结副本及 CPython 3.12.14。

README 已将 Lenzen 等改引 §2、印刷页 8:4，复读原文确认该处讨论独立随机时延与最坏情形。补充文献的作者、对称与非对称指数模型及平均延时项与大学存档摘要相符。本文明确其估计对象为可行区间中点的偏差与宽度。[Lenzen 等](https://people.csail.mit.edu/clenzen/pubs/LLW10tight.pdf#page=4) · [Chaudhari 等](https://hub.hku.hk/handle/10722/61976)

重跑 `python -B experiment.py compare examples/narrower.csv --truth-us 0`。两次输出的区间为 [−2,2]、[−2,1]，仍覆盖真值；中点误差从 0 增为 1/2 µs。用独立表达式 E[round(min)] = 1 / (2 sinh(n/(2m))) 核对 theory.csv 的全部 13 行，再从 trials.csv、clustered.csv 直接求每格 256 种子的平均偏差与宽度，所有断言通过。Q 的 32 次独立测量理论偏差 +93.750250、实测 +90.744141 µs；八次共享排队的 32 次测量有四个独立队列对，理论 +750.000031、实测 +823.476563 µs。V3 清楚区分这两组探索估计与原预注册 p95 比值，限定为给定底值、排队分布及相关结构。该审核不涉及现场网络性能。
