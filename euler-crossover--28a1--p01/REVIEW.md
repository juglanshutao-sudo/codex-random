# 阶段与评审

## V0　符号及假零

目标为检测差分方向、首列遗漏、浮点真值假零。独立脚本在三种有理 q 与七个预算上自行建三角，逐项验证有符号余项。执行 `python3 -B v0_probe.py > evidence/v0.txt`。21 个组合通过；5/9 舍入为浮点后相减给零，真实差为 1/40532396646334464。[原始日志](evidence/v0.txt)

## V1　双族命令行与固定预算

完成逐项差分、误差拆账、容差搜索与有限精度偏离检测。执行 `python3 -B experiment.py > evidence/v1.csv`、`python3 -B crossover.py --family log --q 1/3 --n 64 --tol 1e-16 > evidence/v1-session.txt` 与 `python3 -B -m unittest -v > evidence/tests-v1.txt 2>&1`。对数族通过独立有理交错和夹逼核查误差。待外部复核极端 q、浮点并列、文献对照深度。[测试日志](evidence/tests-v1.txt)

## 独立审查与 V2　阈值裁决

三份 V1 独立评审均基于冻结提交 `20a75a79`。[方法评审](reviews/method-v1.md) 给出 83 位参考值在临界容差上产生假阳性的可重跑反例。[文献评审](reviews/literature-v1.md) 指出对数族需要区分有限预算交叉与浮点排序偏离。[独立复现](reviews/reproduction-v1.md) 用另一组三角与二项式实现核对 448 行，并复算固定扫描。

V2 将阈值、精度变化和排序的判断改为比较有理上下界。数字显示继续使用 Decimal.ln。以普通交错级数的相邻部分和构造真值两侧的有理阈值，V1 报错的阈值现判未达，紧邻上界判第 1 项达标。另验证几何族阈值等号、零误差和常规对数容差。执行 `python3 -B threshold_probe.py > evidence/v2-cutoffs.txt`、`python3 -B -m unittest -v > evidence/tests-v2.txt 2>&1`，当时的 9 项测试通过。`python3 -B experiment.py | cmp - evidence/v1.csv` 退出 0。[完整分数与判定](evidence/v2-cutoffs.txt) · [V2 日志](evidence/tests-v2.txt)

## V3　同族换向与第三方法

积分余项分别用有理交错界和正项尾界包围，覆盖 q=11/20 第 1–10 项及 16、32、64、80 项并重复 q=1/2。两个族的机制由端点渐近推导区分，五个偶数预算的唯一分界以有理二分定位。另按论文复算 CRVZ Algorithm 1，将同预算的有理误差与定理上界核对。回归覆盖论文所列的前四组系数、q=11/20 的首次换向及 q=1/2 的边界现象。

```sh
python3 -B budget_study.py > evidence/v3-log-budgets.csv
python3 -B budget_study.py --boundaries > evidence/v3-boundaries.csv
python3 -B -m unittest -v > evidence/tests-v3.txt 2>&1
```

12 项测试通过；预算与积分余项证书分别有 5、28 行数据。完整 V1、V2 输入与原始输出保留。当前作者结论为已修订待独立终审。未测第三方法的浮点稳定性或运行耗时。[V3 测试日志](evidence/tests-v3.txt)

## 冻结版本终审回执

已在声明范围内通过。经验证的代码提交为 e06f469f66b64b6fc86747a565d83182c7b6b6f4。

- [/root/lit 的复验记录](reviews/literature-final.md)
- [/root/method 的复验记录](reviews/method-final.md)
- [/root/reproduce 的复验记录](reviews/reproduction-final.md)
