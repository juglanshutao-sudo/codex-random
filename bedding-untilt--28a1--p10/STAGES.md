# 阶段记录

## V0 · 校正符号与方位约定

目标是用可反驳的数值预期判断还原旋转的正负号。在垂直倾向剖面中分别计算沿倾向、垂直及横向分量，测试水平层、走向轴和顺层向量；两个候选旋转方向分别对照随附的 80 条 PmagPy 原始参考解。通过条件为正确候选全部落入 0.05°（加 10⁻⁶° 浮点余量），反向候选应出现不一致。实测正确候选 80/80，反向 0/80。V0 只验证几何，无 CSV 连接和均值。[试验源码](experiments/v0.py) · [原始结果](evidence/v0.log)

```sh
python3 -B experiments/v0.py
```

## V1 · 现场方向到两种坐标的可回查记录

实现独立的三维 Rodrigues 校正，串联输入校验、站号连接、样本/站两级 CSV；加入抵消、竖直方向标记和两平均方向空间夹角。引入具名站和实样、原行映射、参考答案、离线转换脚本与 CLI 测试。按随附 Jan Mayen 样本复算六站，同一版参考表的两条差异保留为 `inspect`，差异成因未定。八项测试覆盖几何不变性、外部算例、真实站表、错误处理和重试保护。独立复核待排。[复算原始结果](evidence/v1-audit.log) · [测试原始结果](evidence/v1-tests.log) · [演示命令及输出](evidence/v1-run.log)

```sh
python3 -B prepare_data.py data
python3 -B untilt.py data/pmagpy/directions.csv data/pmagpy/bedding.csv demo/pmagpy
python3 -B untilt.py data/jan_mayen/directions.csv data/jan_mayen/bedding.csv demo/jan_mayen
python3 -B audit_examples.py
python3 -B -m unittest discover -s tests -v
```

演示 CSV 已附于 demo 目录。再次执行两条生成命令时换用新目录，方便保留待比较结果。
