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

## V2 · 源观测与已有图的保全

批次负责人作为专项实现助手，复核独立报告提供的硬链接写坏原档路径。现在先核对文件身份，再在目标目录完成临时 SVG 并原子替换。新增端到端测试将观测副本与 .svg 名称硬链接，检查拒绝及 SHA-256 不变；独立旧图在无数据可画时也保持内容，随后正常制图成功。9 项检查均通过。结果见 evidence/v2-tests.txt。V3 将比较薄夹层对分段结论的影响。

## V3 · 在原始观测中复核薄夹层

2026-12-03。收到已冻结的 V2 后先重跑 9 组测试，包括硬链接源文件、失败时既有 SVG、成功替换与临时文件清理，9 组均通过。依据 Gilson 等（2018）处理小于 100 m 非逆温夹层的方法，在同一原始站档中建立严格基线与受限合并两种计算。可调回落上限及恢复前峰的要求是本工具的自设变量。JSON 保留所有相邻升温段之间的决定和来源，CSV／终端说明实际纳入的夹层，图上用紫色虚线指示这些观测。小于门槛的严格段也参与候选生成，然后对组合层作最终筛选。[论文](https://doi.org/10.1029/2018JD028886)

| 命令（项目根） | 实际结果 |
| --- | --- |
| `python3 examples/sensitivity.py` | 8 组设置 × 2 次实测。00 UTC 原严格地表层止于 572 m；放宽夹层深度界限由 85 m 至 86 m，L8–9 得以纳入，层顶升至 1358 m。12 UTC 的 176 m 等温段只有在第八组 180 m 方案中连通。[原始敏感性表](examples/sensitivity.csv) |
| `python3 sounding.py examples/edge-cases.txt --merge-thin --interlayer-depth 101 --interlayer-drop 0 --format json` | 首测次 L2–5 包含 L3–4 的等温夹层；所有六条中断记录可回查。第二测次独立。[审计](evidence/edge-thin-audit.json) |
| `python3 sounding.py --merge-thin --hour 0 --plot /tmp/fairbanks.svg --plot-top 3000` | 00 UTC 全测次得 11 层，3 km 窗内 2 个完整层。经 Inkscape 栅格化并打开核对，图例标明 100 m／0.5 °C，两处夹层区分于橙色升温边。[成图](examples/fairbanks-merged-00.svg) |
| `python3 tests/test_sounding.py` | 13 组通过，覆盖多步总回落、等号、恢复前峰、连续多个夹层、两侧小段合并后达标、硬中断阻断、CSV 可解析的来源和绘图。默认严格 CSV、00 UTC 表与原图逐字节相同。[记录](evidence/v3-tests.txt) |

该实验只涉及一站一天。两套端点的差值描述算法选择带来的敏感性，真实边界的位置仍受垂直采样限制。版本已交主管安排独立复验。
