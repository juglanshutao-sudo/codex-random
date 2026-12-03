# P04 · V1 独立复现与反例审查

独立复现评审人为 `/root/reproduction`。审查冻结提交 `2f3b0f2dd5346e19df8317681a61092338dc0695`（2026-12-02）。逐个文件以 Git blob 哈希与该提交的项目子树核对后复制至全新的临时目录。以下命令从该目录运行，评审脚本路径以随项目保留的名称表示。运行环境为 Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8。使用单线程 BLAS 与独立可写的 Matplotlib 缓存。逐项比较脚本、审核算例和输出分别见 [repro-compare.py](repro-compare.py)、[repro-v1-check.py](repro-v1-check.py) 和 [repro-v1.log](repro-v1.log)。

## 原样复跑

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m unittest -v
python study.py run --profile full --datasets 100 --out ../orig4
python study.py summarize ../orig4
python docs/reviews/repro-compare.py evidence/v1 ../orig4
python controls.py
PYTHONPATH=. python docs/reviews/repro-v1-check.py
```

6 项测试通过。84 格、8,400 个训练集、420 条方法风险及 840 条成对排名均重现。逐次存档全部 8 个数组逐元素严格相等；条件表及图像也重现。manifest 仅运行秒数字段不同。独立测试行核对两种分布的标准化误差分别为 0.364 和 −0.349；折内稠密计算最大绝对差 1.94×10⁻¹⁶。

## 新种子和反例

审查脚本直接构成协方差矩阵，用稠密求解、slogdet 和四折训练/验证评分，独立于项目的样本 SVD 风险及 CV 实现。新种子 91723，强尖峰 p=16、n=21 的 400 次里有 298 次 OAS 与 CV 的排序翻转，365 次最优强度相差至少 .10，390 次两种最优强度不同。在 p=16、n=21 的球形总体另取 200 次，全部最优强度一致。

把球形高斯维数改为 2、样本量改为 4，1,000 次里有 34 次最优强度不同，其中 32 次相差至少 .10。第 22 个重复（从 0 计）的样本特征值为 [.46456665, 3.56324697]，Frobenius 与预测最优强度分别为 1 和 .9。这里的总体仍然是标准高斯，无需重尾即可推翻球形普适一致的推测。与原研究高斯固定网格的 1,200/1,200 成果完全相容。

## 判定

原数据与核心强尖峰结论重现。球形结果应保留原有“固定网格”的限定；建议把本审查给出的高斯小样本反例写入第二阶段对照，而不要将是否重尾用作两种最优强度一致的判准。原样本中 71/100 次排名逆转可以照实引用。
