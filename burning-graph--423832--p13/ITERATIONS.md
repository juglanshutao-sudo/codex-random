# 实验记录

- V0 · 最大风险是平行边既影响倾倒阈值，也影响燃烧和计数。运行 `python -B evidence/v0.py`，独立手算式试验遍历二顶点的 12 种稳定高度，得到 8 个常返态、4 个禁形，与约化行列式 8 一致。[输出](evidence/v0.txt)
- V1 · 实现读入并校验图、批量消稳、同步分层燃烧、禁形、精确行列式与受穷举规模约束的核对。用 `python -B burning.py examples/bridge.json --count` 及第二个禁形例生成 JSON。六组标准库测试通过，覆盖 80 位整数、自环、并边、同时燃烧、输入错误与限额边界。[输出 1](evidence/bridge.json) · [输出 2](evidence/blocked.json)
