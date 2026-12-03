# 热步竞时 · V1 独立复现评审

评审人为 `/root/review_rep`，未参加本项目研发。冻结 V1 为 `4815ade19056aa59f43efd1bf7c5f6376209eadb`。于冻结项目目录运行 `sh reproduce.sh "$tmp/batch"`。项目测试 5/5 通过。输出如下。

```text
861 candidate records, 24 paired comparisons, 176 stage records
0 invalid candidates; max modal gap 3.177e-13
```

将新生成的 runs.csv、stages.csv、matched.csv 逐一与 results/ 用 cmp 核对，全部退出 0。另运行 `python -B study.py compare --n 8 --time 0.03125 --tol 1e-13 --field high`，两种方法各字段及 ratio 均清楚显示 `no qualifying candidate`。

## 独立反例及新测量

V1 对超步起点扰动有图，正文提到了阶段内部注入的局限，但没有测量后者。固定 N=64、s=8、ν=0.001，用 Python 标准库 math 独立按公式计算每阶段 dt、最高频因子 kᵢ=1−4N²dtᵢ。分别取 |prod(k[:i])| 与 |prod(k[i:])|，后一项回答“在第 i 个子步后增加单位棋盘格扰动，传到周期末还剩多少”。未调用项目的谱函数。

```text
order        maximum prefix    maximum suffix   suffix begins after   end gain
short-first  1                 5174.414567607   stage 4               0.8842959220197926
long-first   5174.414567607    1                stage 8               0.8842959220197927
```

短步优先在起点扰动读数上稳定，第 4 阶段后引入的微小误差仍可放大五千余倍。这与报告给定的前缀结论相容，也界定其应用场景。可通过公开对照表或图给出前后缀最大增益、阶段和频率，并用生产推进器做一次单模态注入验证。

另外，`python -B study.py compare --n 4 --time 1e308 --tol .01 --field low` 通过“有限正终时”参数验证，随即在 heat.py 的周期数计算抛出 `OverflowError: cannot convert float infinity to integer`，超出了 README 对自选输入的承诺。

**V2 验收意见。** 对超大但有限、无法执行或无可表示周期数的参数给出可读错误。对于阶段扰动，短步优先的输入增益 1 和阶段 4 注入增益约 5174.414568 应在独立探针中同时成立；原有 24 组达标比较应继续可复算。
