# 阶段日志

## V0 · 相邻点是否真能支持表观升温

2026-12-02。先提取 00/12 UTC 原始头和所有观测行，用最小脚本检验最难假设：直接用原文件固定列能否复算首层，丢掉缺温行会不会制造连接。执行 `python3 prototype/probe.py`，首段 135–572 m，437 m，19.4 °C。单独注入 −8888 和 −9999 后，先丢掉缺温行均得到虚假相邻的 5.0 °C 升温，逐行判定均有 0 条支持边。V0 只查首个增温段；全测次边界和质量旗留待 V1。[脚本](prototype/probe.py) · [原始输出](evidence/v0.txt)

## V1 · 全测次可运行工具

2026-12-02。增加按头声明计数的解析器、逐层质量依据、严格升温段、筛选、CSV、JSON、SVG 及压缩输入。读者能从层表回到原始行和触发结束的行。有压段和仅风段都有原始位置；风段的缺温逐条记录。默认实测得到两次共 21 层，00 UTC 共 72/157 个可用温高对，12 UTC 共 67/176 个。用 Inkscape 渲染并查看成图，坐标与单位清楚，3 km 视窗可对照 3 个完整层，图侧表同实际输出一致。

| 验收步骤 | 结果 |
| --- | --- |
| `python3 sounding.py --hour 0 --plot /tmp/fairbanks.svg --plot-top 3000` | 返回 0，SVG 的 3 个完整层可按原始行查找，全层表有 12 层。 |
| `python3 sounding.py examples/edge-cases.txt --format json` | 两个时次隔离，等温分界、无地面旗、两类缺测、未知温度旗、超距和倒序均得到可定位的结果。 |
| `python3 tests/test_sounding.py` | 8 个端到端测试组通过，覆盖阈值等号、单压缩成员、完整源摘要、破损计数、输入保护及断线绘图。[日志](evidence/v1-tests.txt) |
| `python3 sounding.py --format csv` | 21 个数据行及 1 个表头；首条起止行 2–8。[成品](examples/layers.csv) |

尚待独立复核。在已验证的 Fairbanks 两个测次外，不同站的稀疏采样会改变有效分段数；本轮未作全球站点统计。

另以官网整站 ZIP 原件直接执行 `python3 sounding.py /tmp/fairbanks-station.zip --station USM00070261 --date 2000-01-01 --hour 0 --format csv`，得到同一首层 437 m / 19.4 °C，归档头 1938134、层行 1938135–1938141。摘录和全站归档对应的结果都可复查。[整站输入的原始 CSV](evidence/full-station-00.csv)
