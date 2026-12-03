# Repeatability Ledger · 最终方法复验

独立方法评审 /root/methods，原 V1 评审人，未参加实现。冻结提交 `c54d2767541f1c402ddc5245d1be4986c71c49e7`。按该提交的 `git ls-tree -r` 清单逐文件校验 Git blob SHA-1 后在临时副本执行；CPython 3.12.14、NumPy 2.3.5、SciPy 1.17.0。

**通过。V1 的 M1 阻塞关闭。** 原 CSV 反例在修订版的正常命令行入口给出正确区间；全部 36,000 个注册端点记录的覆盖判定均未因修复改变。固定工件数的追加试验同时检验了精确复制与有限样本正态基准。

## 原问题与复算

- 核读 `protocol.md`、`agreement.py`、`study.py`、`sensitivity.py` 和修订说明。现在按工件保存均值和件内中心平方和，并在每个重抽样内用自己的原点合并工件间差异，解决遗漏首个离群件时方差由原始矩相减造成的数值损失。
- 实际运行 `python -B study.py analyze evidence/regression/outlier.csv --seed 1 --draws 10000`。每件一次、差值 [10⁸,0,.25,.5] 时，B/C 下端区间上界都为 0.192505，上端区间下界都为 0.407896 μm。进一步穷举四个工件有放回抽四个的全部 256 种索引，用显式展开的 `mean ± z*std(ddof=1)` 做参照；B/C 与参照的最大绝对差均为 0，包含所有不取首件的小尺度重抽样。
- `python -B study.py run --out /tmp/batch7f/methfinal-p3a`、`python -B check.py /tmp/batch7f/methfinal-p3a` 通过六项检查、36,000 个唯一记录、108 行摘要和六项样例区间复盘。重跑的 `trials.csv.gz` 和 `evidence/revised/` 已发布版本字节相同。独立逐键对照 `evidence/reference/` 原长表与修订长表，重算 0.4±z 的覆盖：0 次命中翻转，点或边界最大改变量 1.3406×10⁻¹⁴ μm。

## 固定预算和固定工件数

- `python -B sensitivity.py run --out /tmp/batch7f/methfinal-p3b` 后执行 `python -B check_sensitivity.py /tmp/batch7f/methfinal-p3b`。48 项摘要、无件内差异条件、两个不符合条件的样例、非中心 t 反解检查均通过；`diff -rq evidence/sensitivity /tmp/batch7f/methfinal-p3b` 相同。
- 直接从 `allocation-trials.npz` 取 800 个实验，同八件固定潜在读数的每件一次、每件复制 12 次、按符号复制 8 或 2 次三种设计中，C 与精确法的所有点和区间边界分别逐项相同，最大差均为 0。正态精确法在 8×12 设计的实测覆盖为 95.50%/94.25%；C 为 78.625%/77.50%。固定 96 个读数时，96×1 的 C 覆盖为 92.50%/91.75%，下端平均宽度由 1.9753 降为 0.6621 μm。额外的 8×1 和 8×sign 是等工件数对照，后者平均 40.09 对，二者均未混入等 96 对预算的比较。
- 另外用独立种子 29919 生成 200,000 组八件标准正态数据，直接以样本均值、样本标准差及反演的非中心 t 分位点评价总体两端 ±z，边际覆盖分别为 95.0110% 和 94.9975%。这为固定八件时的有限样本基准提供了独立试验。

**证据边界。** 两端覆盖分别判读。新增精确对照要求独立正态工件、正总体方差及无件内误差，精确复制次数不会增加工件信息量。该结论和复制试验属于事后深化。公开 Git 本身无法单独证明主要判据的精确试前时间。未发现需再修订的方法问题。
