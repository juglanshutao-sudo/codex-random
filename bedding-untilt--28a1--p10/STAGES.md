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

## V2 · 把独立评审复现的静默失败改为错误退出

独立初审污染一条外部参考后，V1 审计仍返回 0。改为逐一检查 80 个样本及行号，六站成员、参考数值与原始站表、类别和两个异常分离角。报告同时输出全部比较；只要验收条件改变，就打印出错行或站号并退出 1。复现时将临时副本第一行参考偏角从 37.5° 改为 47.5°，审计打印 79/80，指到 row-001，返回 1；原始文件仍可通过。[独立初审](reviews/practical-v1.md) · [故障原始输出](evidence/v2-fault.log) · [V2 初次回归](evidence/v2-tests.log)

```sh
python3 -B audit_examples.py
python3 -B experiments/audit_fault.py
```

未闭项为两个样本站均值与参考站表的关系，进入 V3 追查。

## V3 · 按站表列名追到标本，并量化抽选和方位的影响

新纳入同一上游目录的标本表。依照六条原始站表逐个连接其 42 个标本和关联样本，再以相同等权算法对比。六条标本均值全部吻合参考站表，只有两站出现样本/标本偏角差异。两个待复核的均值可定位到 13 对具名样本与标本，再按单行替换增益排序。穷举留一与统一方位旋转说明了两站不同的敏感性。对历史成因没有判据。新加入的追踪和故障注入回归随原用例一并执行，共 13 项通过。[逐行溯源结论](FIELD_NOTES.md) · [全量样本敏感性](evidence/v3-members.csv) · [原始测试输出](evidence/v3-tests.log)

```sh
python3 -B trace_stations.py
python3 -B trace_stations.py --members
python3 -B -m unittest discover -s tests -v
```

V3 已提交独立终审。未对论文或原始野外定向的质量作出推断。
