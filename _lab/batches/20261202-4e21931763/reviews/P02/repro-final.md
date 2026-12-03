# P02 独立复现终验 · 评审 C

2026-12-03 UTC，Linux x86_64，Python 3.12.14。以 `git archive 4fac197b3d08d89d377e3b2ca9cff7f30828c7c7:monotone-page--4e21931763--p02 | tar xf - -C "$d"` 将该提交的项目子树解入专属临时目录，后续命令从该目录运行。作者源树未经修改。

**通过。** 标准库实现的四张固定表、十六组策略、六张表的决策诊断和三位表普查均逐字节复现。固定整数平局的差异与是否必须多翻位可以分开判断。

主要命令为 `python -B wom.py compare`、`python -B wom.py diagnose`、`python -B census.py`、`python -B verify.py`。分别将输出与 evidence/comparison.json、diagnosis.json、three-cell-census.json、verification.json 用 `cmp` 核对。上轮独立反例重现三位表上的 3/2 与 15/8。

此次独立复算用按请求递归的有理数求解器，不导入项目模块。对合法三元三位满射表扩大普查，允许未赋义的物理状态，并将空页取值限定为 0 或未赋义。22,344 张表中，1,892 张出现整数平局损失；没有任何一张通过突破最低翻转数而改善。限制回作者的全集时准确返回 1,932 张、192 张平局损失、零张强制多翻有益。四位见证表上的三个均值独立得到 29/16、29/16、35/16。这个扩展验证了更多部分定义表，四位最小性的普遍性另依赖文中对剩余三位的支配论证。

上轮反例与新增独立程序的运行命令分别为 `python <评审目录>/repro/counterexample.py` 及 `python <评审目录>/repro-final/independent.py`。[独立程序](repro-final/independent.py) · [本次输出](repro-final/output.txt)
