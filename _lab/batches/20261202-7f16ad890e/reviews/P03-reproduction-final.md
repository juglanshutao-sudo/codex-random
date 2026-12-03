# P03 最终独立复验：异常工件回归与固定读数预算

**通过可重复性复验。首轮报告的异常工件数值错误已在用户 CSV 入口消除。** 复验者 /root/reproduce 未参与实现。冻结版本 `c54d2767541f1c402ddc5245d1be4986c71c49e7`；旧版 `b34a5ce8c85129cf07f96d8a9094f3312a6ab1a3`。由冻结 Git blob 建立新的 repeatability-ledger--7f16ad890e--p03 目录，逐项核对对象 ID。Linux、CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0、Matplotlib 3.10.8。

```sh
sha256sum -c evidence/protocol.sha256
python study.py analyze evidence/regression/outlier.csv --seed 1 --draws 10000
python study.py run --out ../r3
python check.py ../r3
python figure.py ../r3/summary.csv ../r3/coverage.png
python sensitivity.py run --out ../r3alloc
python check_sensitivity.py ../r3alloc
diff -r evidence/revised ../r3
diff -r evidence/sensitivity ../r3alloc
```

**原错重放。** 对同一 CSV 的四个单读数工件 [10⁸,0,.25,.5] 在旧版及冻结新版分别执行 analyze。读取下端点区间的上界和上端点区间的下界，旧版 B 为 .437500/.125000，C 为 .315002/.266448 μm；新版两法均为 .192505/.407896 μm。进一步用 `itertools.product(range(4),repeat=4)` 穷举 256 个抽样次序，把数据逐行展开，在 numpy.longdouble 中以样本均值±z·样本标准差计算两端。将异常点分别设为 +10⁸、−10¹¹，所有抽样上 B/C 差均为 0；每个条件都有 81 个抽样次序遗漏异常件，这些样本两种方法与逐行展开的最大端点绝对差均为 5.77×10⁻¹⁷ μm 以内。

**六个主场景。** 6 项测试通过，重新生成的 6 个主实验文件与 evidence/revised 逐字节一致。逐键对照旧版及新版的 36,000 条端点记录，点估计、区间下端、区间上端的最大绝对变动分别为 7.11×10⁻¹⁵、7.33×10⁻¹⁵、1.341×10⁻¹⁴ μm；用目标端点重算，命中状态变动 0 条。原异常确实影响构造的 CSV，注册覆盖率结论得以保留。

**探索性精确基准。** 3 个分配实验文件逐字节一致。从 allocation-trials.npz 的 estimates 数组直接取下端点的区间两列与 0.4−Φ⁻¹(.975) 比较。8×12 时 C 和精确基准各命中 629/800、764/800，平均宽度 1.97527、3.05891 μm；96×1 时为 740/800、761/800，平均宽 0.66214、0.69515 μm。配平读数数目仍可得到不同覆盖率。精确基准只适用于独立正态工件、工件内完全复制，区间为单端点边际区间。无剩余可重复性阻塞。
