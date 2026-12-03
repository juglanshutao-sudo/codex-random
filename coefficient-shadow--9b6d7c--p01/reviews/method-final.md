# P01 方法与实现独立终验

批次 `create_batch 20261202-9b6d7c`，非 Dot；复验人 `/root/review_method`。冻结提交 `e761d4ac22549651ac87c1efd7030c8474753537`，项目子树 `cbcffa9f94e679b0c68a287fa66c7e0882b68a71`。Linux x86_64 6.18.64，Python 3.12.14。以 `git ls-tree -r e761d4ac -- coefficient-shadow--9b6d7c--p01` 对每个文件核对 `git hash-object` 后复制到独立临时目录，以下命令从该副本执行。

## 原问题的实际复验

在独立进程中复用 method-v1.md 的故障注入，只把 d₂=[4] 的计算结果 H₁ 从 Z/4 改为 Z/2，再调用 `experiment.sweep(120,[2,3,5,7],Path('bad'))`。现在在次数 4 处抛出 `ArithmeticError: H1 at attaching degree 4 disagrees with Z/4`，目标目录下 0 个 CSV。检查源码，observed_order 由所得挠因子相乘，扫描也比对整个群及自由秩。该问题已关闭。

在副本运行：

```sh
python -B -m unittest -q
python -B experiment.py --out primary
python -B same_order.py --max-power 7 --out order
python -B shadow.py examples/order16-2x8.json --compare examples/order16-4x4.json --primes 2 3 5 7 --modulus 4 --json > independent-ring.json
for f in primary/*.csv order/*.csv; do cmp "$f" "evidence/${f##*/}"; done
cmp independent-ring.json evidence/order16-ring.json
```

15 项通过，五张 CSV 和环系数 JSON 逐字节一致。测试还覆盖 3×3 对角矩阵的 4501 位行列式导出与 2000/2001 位输入边界。主扫描四个面板的碰撞数仍为 3540、1940、1300、957。

## 固定阶与系数环

独立枚举 1 至 7 的有序分拆。对 e−1 个可能的隔板位置遍历全部位掩码，对每种切分所得段长 a 转为 2ᵃ，排序后去重。将集合与 order-groups.csv 各阶的原始因子逐项对照。44 个群均出现恰好一次，因子乘积等于 measured_order。逐个素数 p 检验维数 (1,k,k)，其中 k 是能被 p 整除的因子数。在单一阶层中直接两两比较 k，阶 2、4、8、16、32、64、128 的碰撞对数依次为 0、0、0、1、2、7、13。

对首次冲突的两个群，直接循环所有 (x,y) 元素并计数 4x=4y=0 的解，Z/2 × Z/8 有 8 解，Z/4 × Z/4 有 16 解，对应环阶序列 (4,8,8)、(4,16,16)。独立计数与 JSON 中每一维的结果一致。环阶的差异足以作此例的区分见证，普遍的同构判断仍需更多信息。本次签署仅覆盖小秩有界模型、原 120 个次数与新增的 44 个有限阿贝尔 2 群。结论通过。
