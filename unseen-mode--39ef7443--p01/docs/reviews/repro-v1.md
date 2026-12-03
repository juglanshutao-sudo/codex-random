# P01 · V1 独立复现与反例审查

独立复现评审人为 `/root/reproduction`。审查冻结提交 `2f3b0f2dd5346e19df8317681a61092338dc0695`（2026-12-02）。逐个文件以 Git blob 哈希与该提交的项目子树核对后复制至全新的临时目录。以下命令从该目录运行，评审脚本路径以随项目保留的名称表示。运行环境为 Python 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8。使用单线程 BLAS 与独立可写的 Matplotlib 缓存。逐项比较脚本、审核算例和输出分别见 [repro-compare.py](repro-compare.py)、[repro-v1-check.py](repro-v1-check.py) 和 [repro-v1.log](repro-v1.log)。

## 原样复跑

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m unittest -v
python run.py --mode study --out ../orig1
python docs/reviews/repro-compare.py results/study ../orig1
python run.py --seed 91723 --reps 400 --out ../fresh1
python run.py --seed 91723 --reps 400 --p .02 --d 12 --out ../weak1
PYTHONPATH=. python docs/reviews/repro-v1-check.py ../fresh1 ../weak1
python run.py --d 1e-200 --reps 2 --out ../tiny1
```

8 项测试通过。57 格、每格 100 次、三臂共 17,100 条原始数据，压缩文件和图像逐字节一致。三份 CSV、运行参数都一致。主格联合漏报为 90/100，Wilson 95% 区间 [0.826, 0.945]。全网格 798 行汇总及 684 行配对结果重现。

## 独立数据和反例

新主种子 91723 给出基础提议 353/400 次联合漏报、400/400 次大误差。保护提议 0/400 次通过和 128/400 次大误差。直接 MC 大误差 0/400。在独立生成器 331820 上，审查脚本使用 SciPy 常规正态密度、直接密度比及另一套随机数调用次序重新采样，复得基础提议 400/400 次大误差，其中 352 次根本没抽到次峰。

将次峰质量降到 .02、间隔升至 12，保留阈值 .075。在 400 次里，364 次完全没有右侧样本，区域概率估计为零；这 364 次全部通过诊断，且全部未越过误差阈值。其余 36 次抽到了次峰，反而全有大误差。独立生成器给出同一反例，352 次未访的全部低于阈值，48 次有访的全部超限。这限定了“漏掉次峰”与“估计存在足够大的绝对误差”的联系，亦是可供读者重算的、网格外的例子。

## 须修订的边界

用户接口接受任何 0 < d ≤ 100。最后一条命令退出 1，报 `OverflowError: (34, 'Numerical result out of range')`，位置为 `study.truths` 中角频率平方。主网格与结论不受影响。应明确双精度可支持的最小间隔并在入口拒绝，或提供稳定评估；添加该合法输入的回归验证。复审需同时检验输出估计的余弦求值是否在给出的范围内有意义。
