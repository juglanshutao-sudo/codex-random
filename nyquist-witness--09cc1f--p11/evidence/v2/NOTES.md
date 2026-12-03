# V2 数值与计数修订

在修订前运行评审者指定的六阶系统，固定网在错分部分开环轴极点后给出 P=2，且导出了原始计数 2；自适应网对分母零点求值并触发 ZeroDivisionError。另用 K=7.999、8、8.001 的三阶系统核对到未决响应仍导出 z_est=0。两者见 [V1 实测](before.txt)。

修订后在计算 P 与求值之前，把分母 D(jω) 拆成以 ω² 为自变量的实部、虚部。对低次数部分及其导数产生候选，再在原始两个非零部分分别按自身的系数尺度检验残差；重根在低阶导数中可成为单根。纯偶或纯奇部分也可用同一规则判别。根聚集和浮点舍入使虚轴附近某些多项式无法区分，此时容许保守未决。真正求值时另检查分母 Horner 结果相对于其系数绝对值界是否有可用精度。拒绝时记录实际已调用次数，禁用计数。V2 的独立评分直接求完整闭环特征根，并用导数估计舍入敏感性。乙终审触发的后续修订为零导数加入精确计数后备路径。[终审修订](../v3/reference-recheck/NOTES.md)

现在 open_axis_pole 同时给出疑似轴频率和空的 P、Z；critical_point 与 budget_unresolved 保留折线 z_raw，但用于判断的 z_est 为空。输出中的 W 始终是折线指标。普通成功结论的 z_raw 与 z_est 相同。

复验命令与数据：

```sh
python -B run.py examples/repeated-pole.json --out repeat
python -B run.py examples/boundary.json --out cross
python -B verify.py
```

两法对 (s²+1)³ 在 ω=1 提前返回 open_axis_pole，求值次数都是 0。[重复极点结果](repeated-pole/summary.csv)  K=8 时同时识别 ω=√3 的闭环边界；两法的 z_est 均为空，原始折线值为 0。对 7.999/8.001，自适应恢复 0/2，固定保留未决。[扫频结果](boundary/summary.csv)  回归覆盖四种方法、四个重数与三个频率的开环轴极点，还包括混合奇偶、近轴但可分的低阻尼、一阶零频穿越等输入。[实际断言输出](verification.txt)
