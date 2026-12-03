# 研发记录

## V0 · 单点预研

目标是独立验证登记给出的见证。以 Fraction 完整枚举 3、4 位候选，运行 `python3 -B evidence/v0/probe.py` 得到 `x=73/64 q=4 p=3 middle=9/8 via=1 direct=5/4` 及 PASS。原始脚本和标准输出分别保存在 evidence/v0/probe.py、evidence/v0/stdout.txt，SHA-256 前 12 位分别为 01277cfb5761、91f9008e1c33。此时仅有已知样本，尚缺全域枚举与向奇模型。

## V1 · 两条路径与全域证据

增加整数商余模型、独立枚举邻值模型、单点人读与 JSON 输出、全域分层统计、最小整数与最短分母见证、可还原失败输入的闭区间导出。执行 `python3 -B relay.py matrix --check` 得到 70 行报告；执行 `python3 -B relay.py matrix --runs` 得到 1,524 条原始区间。运行 `python3 -B verify.py`，5 项正常/边界/异常/回读用例通过；其中完整重算 573,440 个精度与输入对。版本由 evidence/V1.sha256 绑定。待独立审查后决定 V2 改动，尚未开展外部硬件或软件库实测。

## V2 · 中点几何独立基线

初审对 V1 所报数值没有提出错误；方法审查发现两个离散算法缺少解析基线，复现审查建议交付可复用的格式转换夹具，文献审查将范围限定于当前正规 binade。[方法](reviews/method-v1.md) · [复现](reviews/repro-v1.md) · [文献](reviews/literature-v1.md)

V1 的 scan 只有计数，matrix 没有预测列。V2 在 scan 解释每个中点的危险侧长度，并用独立几何式与枚举比较；matrix --baseline 可导出预测、实测与残差，原矩阵的默认格式仍可直接回读。执行 `python3 -B relay.py matrix --baseline --check`，70 行的残差全部为零；用 6 组参数覆盖 q=p+1、q≥p+2、S=1、S=2，其中 g=12、p=11、q=12 得到 nearest=0、odd=1024。运行 `python3 -B verify.py` 的完整结果存于 evidence/v2/tests.txt。源码与可变文档的当时版本由 evidence/V2.sha256 绑定。高位宽的有符号区间和实际格式位串尚待 V3。

## V3 · 直接定位高精度反例

方法审查要求把计数推导扩展到有符号区间与高位宽查询；复现审查提出格式转换回归夹具。新增 locate 按目标格或精确输入定位，输出闭区间和实际的两条转换结果。查询对单个格做整数运算，适用于最多 256 位源小数。matrix --analytic-runs --check 对 1,524 个非空区间的端点与符号逐行复核。新增跨区间进位的 binary32→binary16 可交换十六进制编码、28 行 JSONL 与独立 struct 对照。

高位边界在 g=256、p=254、q=255 的首格给出单点 n=2²⁵⁶+5（−1 ULP）；两侧相邻源点无分歧，末格见证经中间进到 2（+1 ULP）。覆盖 S=1 的空区间、向奇有/无反例、越界格序号和不能精确表示的 binary64 源数。`python3 -B verify.py` 重算 V1 矩阵、V2 解析基线、V3 区间与位串。9 项结果存于 evidence/v3/tests.txt。evidence/V3.sha256 绑定本次代码、数据与文档。当前算法聚焦单个正正规 binade，未覆盖次正规数以及不同指数域；V2/V3 后续独立复验由审查者记录。
