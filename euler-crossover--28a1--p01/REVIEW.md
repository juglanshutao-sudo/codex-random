# 阶段与评审

## V0　符号及假零

目标为检测差分方向、首列遗漏、浮点真值假零。独立脚本在三种有理 q 与七个预算上自行建三角，逐项验证有符号余项。执行 `python3 -B v0_probe.py > evidence/v0.txt`。21 个组合通过；5/9 舍入为浮点后相减给零，真实差为 1/40532396646334464。[原始日志](evidence/v0.txt)

## V1　双族命令行与固定预算

完成逐项差分、误差拆账、容差搜索与有限精度偏离检测。执行 `python3 -B experiment.py > evidence/v1.csv`、`python3 -B crossover.py --family log --q 1/3 --n 64 --tol 1e-16 > evidence/v1-session.txt` 与 `python3 -B -m unittest -v > evidence/tests-v1.txt 2>&1`。对数族通过独立有理交错和夹逼核查误差。待外部复核极端 q、浮点并列、文献对照深度。[测试日志](evidence/tests-v1.txt)
