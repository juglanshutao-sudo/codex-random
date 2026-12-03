# P01 方法与实现独立评审 · V1

批次 `create_batch 20261202-9b6d7c`，评审任务 `/root/review_method`，非 Dot。基线提交 `49be32bb65f9b5f764b38ff91ee45418713b3765`，项目树 `12793f86602d388d1bc7d11550509358852830c7`。平台 Linux x86_64 6.18.64，Python 3.12.14。使用 `git ls-tree -r 49be32bb -- coefficient-shadow--9b6d7c--p01` 的清单，逐个以 `git hash-object` 校验后复制到空的临时目录。以下从该目录执行。

## 方法与结果

从独立副本执行 `python -B -m unittest -q`，8 项通过。执行 `python -B experiment.py --limit 120 --primes 2 3 5 7 --out separate`，将三个 CSV 与 evidence 内同名文件逐字节比较，完全一致。重新打开 panels.csv，对每个面板按第二个次数优先，直接枚举 7140 对，比较两个次数在各素数上的可整除性。四次碰撞数依次为 3540、1940、1300、957，最小对依次是 (1,3)、(2,4)、(2,4)、(2,4)。四个面板用同一组 120 个次数，分母固定，允许公平比较。

在示例 CLI 上，射影平面和 degree-4 的 H₁ 整群分别为 Z/2 与 Z/4，但 F₂、F₃、F₅ 上的维数逐项相等。F₂ 中两例 H₂ 非零的贡献均来自低一维的 Tor。复查了从整数边界的 Smith 因子读取同调挠的前提，整数自由群上的核是直和项。

另用 SymPy 1.14.0 的 `smith_normal_form(A, domain=ZZ)` 交叉验证。用 `Random(61202)` 顺次抽取 96 对行列数（各从 1 至 7），按行生成 −8 至 8 的整数矩阵，再把整矩阵乘一个 1 至 6 的随机整数。将 A 作为两项复形的唯一边界，检查 SymPy 对角线上所有非零项绝对值等于 analyze 的 smith_factors；96/96 通过。

## 需要修订的验证环节

`experiment.sweep` 每次已经计算 integral，但写观测时用了 `(degree, degree, p, *dimensions)`。因此 order_H1 依赖生成器输入，若整数引擎把 4 错判成 2，两者的有限域结果依然一样，原始表仍会声称测到阶 4。已做以下故障注入，仅在独立进程内替换扫描接口：

```python
from pathlib import Path
import experiment as e
real = e.analyze
def wrong(data, primes):
    result = real(data, primes)
    if data["boundaries"][1] == [[4]]:
        result["integral"][1]["torsion_orders"] = [2]
    return result
e.analyze = wrong
e.sweep(120, [2,3,5,7], Path("mutated"))
```

本应由整数基线发现阶数不一致。实际三个 CSV 逐字节与原件相同，且进程成功。建议从已算的 H₁ 自由秩与不变因子取得群和阶，再独立断言它们等于该族理论值；保留 d=1 的平凡群约定。修后以同一注入测试应拒绝，正常研究应保留三个表的数值。此问题影响证据的独立性，本轮额外核对支持目前公布的数值。
