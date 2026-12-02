# P03 V3 最终独立复现

实际 task ID `/root/science_repro`，独立评审丙，未参与实现。2026-12-01 UTC，Linux x86_64、CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0。冻结 commit `78e55c17e387478303d97ecc6b2e18792e587339`、项目 tree `a1f9a50e1e2ba0a291eef3d0868ea1a301b1a161`。从 `/workspace/intake-deda/snapshots/P03/78e55c17e387/mesh-order-budget--deda--p03` 运行，`d=/tmp/independent-deda/p03v3`；V1 条件与结果保留于同目录 repro.md。

## 实跑与登记单元

```sh
python -B mesh.py check
python -B test_report.py
python -B mesh.py full --out "$d/full"
python -B report.py "$d/full"
python -B workload.py --side 512 --steps 8 --rounds 7 --seed 11 --out "$d/work"
```

两个报告契约测试通过。全套 65 例、195 行结构的案例键、n、nnz、带宽与轮廓和冻结数据逐列相同。重新执行 repro.md 完全图，输入、度序、RCM 在 K8 上仍全为 (7,28)。独立把新生成表的全部 seed=71 换为 72，行数和各组种子个数不变，report.py 返回 2，stdout 为空，stderr 指明 `unexpected or duplicate registered row ('32x32', 'grid', 'natural', '72', 'input')`。未登记样本不会进入结果表。

## 链式乘法与计时

作为独立核对，在 3×3 整数矩阵 [[3,−1,0],[−1,5,−2],[0,−2,4]]、向量 [−2,0,3] 上按 [2,0,1] 重排。八次 fixed 在新坐标得到 [12,−6,−4]，chain 得到 [3214208,1133488,−4347440]；分别与稠密矩阵 Ax 和 numpy.linalg.matrix_power(A,8)x 的相应重排精确相等。

512² 网格，nnz=1308672，seed=11，每块 8 次乘法，7 个块，单线程。下表为新生成 summary.csv 的部分原始列，RCM 准备 92617500 ns。

| 工作负载 | 方法 | 每调用中位数 ns | 正收益块 | 回本调用数 |
|---|---|---:|---:|---:|
|fixed|input|1642892.375|0|空|
|fixed|degree|1398218.25|6|空|
|fixed|rcm|1060460.25|7|156|
|chain|input|1662240.5|0|空|
|chain|degree|1527038.375|3|空|
|chain|rcm|863695.375|7|171|

从新旧各 42 条 blocks.csv 独立取 elapsed_ns/steps，按工作负载、方法、块号配对，分别重算 6 行单次中位数、配对差、正数和 ceil(setup/median_saving)。两份汇总均全匹配，两轮最大相对误差同为 4.3482860841151153e−16。作者冻结次的回本为 fixed 187、chain 171。

**判断**　支持注册网格上的结构结论、修正后的报告验收和当前环境下两种 SpMV 工作负载的量级比较。固定与链式的次序和回本阈值会随机器、准备耗时和负载改变。链式回传为八步矩阵乘，不能直接推出完整求解器性能。
