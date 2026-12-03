# 研发记录

## V0 · 单点预研

目标是独立验证登记给出的见证。以 Fraction 完整枚举 3、4 位候选，运行 `python3 -B evidence/v0/probe.py` 得到 `x=73/64 q=4 p=3 middle=9/8 via=1 direct=5/4` 及 PASS。原始脚本和标准输出分别保存在 evidence/v0/probe.py、evidence/v0/stdout.txt，SHA-256 前 12 位分别为 01277cfb5761、91f9008e1c33。此时仅有已知样本，尚缺全域枚举与向奇模型。

## V1 · 两条路径与全域证据

增加整数商余模型、独立枚举邻值模型、单点人读与 JSON 输出、全域分层统计、最小整数与最短分母见证、可还原失败输入的闭区间导出。执行 `python3 -B relay.py matrix --check` 得到 70 行报告；执行 `python3 -B relay.py matrix --runs` 得到 1,524 条原始区间。运行 `python3 -B verify.py`，5 项正常/边界/异常/回读用例通过；其中完整重算 573,440 个精度与输入对。版本由 evidence/V1.sha256 绑定。待独立审查后决定 V2 改动，尚未开展外部硬件或软件库实测。

## V2 · 中点几何独立基线

初审对 V1 所报数值没有提出错误；方法审查发现两个离散算法缺少解析基线，复现审查建议交付可复用的格式转换夹具，文献审查将范围限定于当前正规 binade。[方法](reviews/method-v1.md) · [复现](reviews/repro-v1.md) · [文献](reviews/literature-v1.md)

V1 的 scan 只有计数，matrix 没有预测列。V2 在 scan 解释每个中点的危险侧长度，并用独立几何式与枚举比较；matrix --baseline 可导出预测、实测与残差，原矩阵的默认格式仍可直接回读。执行 `python3 -B relay.py matrix --baseline --check`，70 行的残差全部为零；用 6 组参数覆盖 q=p+1、q≥p+2、S=1、S=2，其中 g=12、p=11、q=12 得到 nearest=0、odd=1024。运行 `python3 -B verify.py` 的完整结果存于 evidence/v2/tests.txt。源码与可变文档的当时版本由 evidence/V2.sha256 绑定。高位宽的有符号区间和实际格式位串尚待 V3。
