# P01 独立终验 A · 错格积分

批次 20261202-05fda3b412，create_batch，无 Dot。评审人为 /root/research_literature，未参与候选设计或研发，回报 /root。初评提交 ab7789a1f28111e1e0def91bc3c8317ae03723af；本次只读冻结提交 400f891132616240ba08d2d6ce8888180d53aaa0 的 alias-quadrature--05fda3--p01。Linux x86_64，CPython 3.12.14。

**判定：支持，初评改进已复验。** 我读了修订 README、quadrature.py、两版本差异、原三项来源的用途，以及修订运行数据。与周期梯形混叠及随机格点文献的直接差距，仍是有限函数调用下能导出、重放并测到真误差的反例。README 现明确区分预知偏移后构造信号，和先固定信号再随机抽偏移。[周期梯形混叠](https://people.maths.ox.ac.uk/trefethen/publication/PDF/2014_149.pdf) · [随机平移误差](https://www.iro.umontreal.ca/~lecuyer/myftp/papers/latlimit.pdf)

**原问题复验。** 在新快照中执行 `python -B alias_lab.py inspect examples/common-blind.json --seed 162501`。固定余弦的随机四网格依然接受 −0.993466417，极差 0.00866992、真误差 0.993466。README 提供完全相同的命令且没有用搜索到的一例估计概率，初评项已关闭。

**新增机制实测。** 执行 `python -B alias_lab.py blind --n 32 --shifts .25 .25 .25 .25 > /tmp/05f-lit-final-P01-repeat.json`，再用 `inspect` 读回该 JSON 并给同四个偏移。常数项为 1，自选组四个均值均为 −3.81639165e−17，极差 0、真误差 1、函数调用数 64。重复偏移是允许的极端输入。四个非负余弦因子的积只在有限位置为零，积分为正，归一化解释成立。

**主实验回归。** `python -B alias_lab.py study --csv /tmp/05f-lit-final-sig.csv` 输出共振族嵌套与随机分别为 64/64 和 0/64，混合族为 32/64 和 0/64。全部 576 行的最大解析差 4.44e−16。新 CSV 与 examples/trials-v3.csv 的 SHA-256 同为 d3faaa7c5a39aeb1c166e5e401a8fa02c50199a01446e47ae77b30f2a68b8a7c。结论限原频谱构造与阈值，真实函数值和累加仍使用浮点。无待修的 A 项。
