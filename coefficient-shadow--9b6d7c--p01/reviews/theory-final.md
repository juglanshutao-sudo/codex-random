# P01 问题与文献独立终验

评审者 `/root/review_theory`，2026-12-03。冻结提交 `e761d4ac22549651ac87c1efd7030c8474753537`，项目树 `cbcffa9f94e679b0c68a287fa66c7e0882b68a71`。在 Linux x86_64 / Python 3.12.14 下，按 git ls-tree 和 blob 核验导出到独立目录 /tmp/theory-final-9b6d7c；以下命令从其项目子目录执行。

**终验通过。** V1 提出的等阶异构例已进入双输入 CLI 和完整分拆实验。对每个 2 群，模 2 的一阶维数为分拆项数，奇素数上的维数恒为零。分拆 1、2、3 各自同长度的分拆数至多一个；4 首次有两种长度为二的分拆，即 1+3 和 2+2。由此独立确定最小发生阶为 16，使用的比较范围是阿贝尔 2 群。对单个对角因子 d 与系数 ℤ/m，一阶商群阶为 gcd(d,m)，二阶核的阶也为 gcd(d,m)。这是有限循环群乘法映射的核像计算，与原文的自由整链群系数定理一致。[Hatcher，定理 3A.3](https://pi.math.cornell.edu/~hatcher/AT/AT.pdf#page=273)

在冻结副本执行 `python -B -m unittest -q`（15 项通过）、`python -B same_order.py --out rerun`、`python -B experiment.py --out v1again`。重开新表后，以 cmp 对比 order-groups.csv、order-collisions.csv 和基线 panels.csv，均返回 0。固定群阶 2、4、8、16、32、64、128 的碰撞对数为 0、0、0、1、2、7、13，覆盖 44 个同构类。

重跑 `python -B shadow.py examples/order16-2x8.json --compare examples/order16-4x4.json --primes 2 3 5 7 --modulus 4`，末尾分别报素域相同、环上阶不同、整数群不同。独立用 gcd 连乘检查两群的 H₁，在 m=2、3、4、6、8 下分别得 (4,4)、(1,1)、(8,16)、(4,4)、(16,16)。最后一项说明仅知道模 8 同调的阶仍不足以区分，模 4 在本例更有分辨力。README 对群阶测量和全体素域的解释均准确。
