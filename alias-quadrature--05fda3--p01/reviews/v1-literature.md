# P01 错格积分 · 独立研究评审 A

批次 20261202-05fda3b412，类型 create_batch，无 Dot，回报 /root。评审人为 /root/research_literature，未参加候选设计或项目研发。初评冻结提交 ab7789a1f28111e1e0def91bc3c8317ae03723af，从 05f-freeze-ab7789a1f2 中的 alias-quadrature--05fda3--p01 读取。Linux 6.18.64 x86_64，CPython 3.12.14。

**判定。** 预设构造族内的主结论获得支持。随机四平移在这个共振族减少被错误接受的信号。它同时拒绝了一个最终积分准确的信号。直接复现出另一个同族余弦的随机漏报，故 0/64 应始终与试验设计一起报告。

**查阅对象和基线。** 我读了 DESIGN.md、README.md、docs/evidence/README.md、quadrature.py、归档 trials.csv 并运行实际 CLI。粗细嵌套和固定四平移的节点集合相同，最终积分在精确算术中必相同，各自的报警量可以不同。随机网格重抽节点，最终积分与诊断同时改变；比较相同 2N 调用数成立，不能由此单独分离“更好的报警量”的贡献。同仓 slewbound-quadrature--deda--p01 从不规则遥测与斜率约束给积分界，alias-observatory--e9485e--p01 选择下一次观测以区分频率，均与这里的有限谱误判研究有不同输入和输出。以 git show 冻结提交下相应 README 查对。

**出处。** Trefethen–Weideman §3 的 (3.7) 附近给出常数项积分与节点求和的傅里叶混叠；L’Ecuyer–Lemieux 给出随机格点方法的方差约减背景；L’Ecuyer–Munger–Tuffin 讨论误差随平移的分布。这些工作已经建立所用机制。本例的增量是可换参的同预算反例、有限四次诊断和逐例真误差。[周期梯形公式](https://people.maths.ox.ac.uk/trefethen/publication/PDF/2014_149.pdf) · [随机格点综述](https://pubsonline.informs.org/doi/10.1287/mnsc.46.9.1214.12231) · [误差分布作者版](https://www.iro.umontreal.ca/~lecuyer/myftp/papers/latlimit.pdf)

**独立复算。** 在冻结项目内执行以下命令，CSV 输出写入本评审专用位置。

```sh
python -B alias_lab.py study --csv /tmp/05f-review-A-lit-trials.csv
sha256sum examples/trials.csv /tmp/05f-review-A-lit-trials.csv
python -B alias_lab.py inspect examples/common-blind.json --seed 162501
```

两份 CSV 都是 0480848639233328730afad70bf410a805dd14a9722e3fcd88ce21bb3950336c。嵌套和随机的假收敛计数在每族 64 例中分别为低频 0/0、共振 64/0、混合 32/0。随机共振全部拒绝，63 个有真误差、1 个积分准确；全部 576 行的解析复核差最大为 4.4e−14。

**独立反例。** 对 k=64、N=32、c=0，以四次 cos(2π·4s) 的解析均值搜索给定种子，随后由 CLI 的独立逐节点值证实。162501 的四个网格均值为 −0.999113712、−0.992198040、−0.990443789、−0.992110128。极差 0.00866992 低于 0.01，因此随机方案接受 −0.993466417，绝对误差 0.993466。评审对种子有意搜索，该例可证存在性，不能估计频率。

**待复验。** README.md 的 192 个信号章节已正确限定样本范围；可由 P01 负责人把种子和复现命令附在共振行后，使读者直接体验协议第二个难点。当前没有推翻主张的缺陷，尚未对后续版本进行复验。
