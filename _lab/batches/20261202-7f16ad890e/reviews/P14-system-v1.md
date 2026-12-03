# P14 余数还原簿 · V1 独立审查

独立评审 systems · 2026-12-03 · 冻结提交 `0c73db2911f57f36f264055c859d36cbd3bd7aee`。以下实验使用冻结文件的临时副本，Python 3.12.14。

## 结论

本次核验通过。逐步 CRT、严格门槛、既约分数和留出预测在已测范围内一致。以下样本使用整数计算，无需浮点容差。

- 运行 `python -B -m unittest -v`，八项测试通过。运行 `python -B check_oracle.py`，界内枚举共 90,077 项，其中 22,472 项有解、67,605 项无解，零分歧。
- `python -B residue.py show examples/negative.json evidence/negative.certificate.json` 实际显示有效模数 11、143、2431，最后一次欧几里得除法记录为 [19,37,-19]，恢复 −37/19。留出模 23、29 分别吻合 15、24。`verify examples/corrupt-holdout.json evidence/corrupt-holdout.certificate.json` 验证了记录留出失败的证书，退出 0。
- 自建边界令分子和分母同时取界，目标 −7/11，A=7、B=11，训练模数 16、24、25。各输入余数由 `(-7 * pow(11,-1,m)) % m` 计算，留出模 13、19。逐一生成三个训练模数的所有六种排列，并对各组调用 `python -B residue.py solve case.json -o book.json`、`verify case.json book.json`。顺序 16、24、25 的模数路径是 16、48、1200；25、24、16 的路径是 25、600、1200。所有顺序都恢复 −7/11 并预测到 10 和 8。`show` 亦显示 −7/11。只给第二条留出预测加 1，校验退出 2，诊断为 `certificate rejected: holdout prediction 1`。

FLINT 明列分子分母上界与严格条件 2ND<m，Sage 的有理重构示例支持数值对照，SymPy 讨论非互素同余处理。证书可重验观察与运算的一致性；训练数据和留出来自独立计算这一前提仍须由数据提供者保证。[FLINT](https://flintlib.org/doc/fmpq/index.html#modular-reduction-and-rational-reconstruction) · [Sage](https://doc.sagemath.org/html/en/reference/rings_standard/sage/arith/misc.html#sage.arith.misc.rational_reconstruction) · [SymPy](https://docs.sympy.org/latest/modules/ntheory.html#sympy.ntheory.modular.solve_congruence)
