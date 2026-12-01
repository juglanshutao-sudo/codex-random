# 开发记录

## V0 · 判断全段求解是否产生可观察差别

在实现动态规划之前，编写 `oracle.py` 和 `probe.py`。固定四词的 81 种词长组合与四种栏宽，直接遍历所有分法。324 例中有 7 例贪心更贵，317 例相同。首个差例和计数见 [v0.json](evidence/v0.json)。这项小规模试验支持实现整段 CLI。

## V1 · 原文可恢复的双算法校样

实现普通空格、固定空格、软连字符、强制 LF 与 CRLF，给出每行的码点区间、胶宽、整数费用、原文切片和不可行原因。命令 `python -B foundry.py examples/press-note.txt --width 18 --json` 复现完整证明。8 个测试通过；640 个生成样本及 15 个固定样本与独立穷举一致。宽 18 的编辑校样证明为 1699 对 2849。证据在 [evidence](evidence/)，CLI 重定向到新文件即可保存结果。开发者自测仅作为复查输入。

## V2 · 独立复查与可量测的校样

[独立报告](reviews/review_systems.md) 对最优路径、费用明细、源文区域、可逆性和非法输入均给出通过结论。复跑 `python -B reviews/systems_probe.py` 得到 480 个独立穷举结果，其中 360 可行、120 无解、5 个有并列最优解；混合换行及特殊字符的 23 字节输入完全可恢复。复跑记录在 [recheck.txt](evidence/v2/recheck.txt)，保留了 V1 原始样例和证据。

为使编辑看到分数空格落在何处，新增 `proof.py`，按原始码点及有理数位置绘制字形、弹性胶和右边界；每行提供源文切片提示。`compare_proofs.py` 另用 Python 标准库固定宽度换行同一段落，给出第五行是否保留 “an” 的可观察差别。新增 XML 回读验证，覆盖可选连字符、XML 特殊字符、固定空格以及硬换行。运行 `python -B proof.py evidence/press-proof.json` 可生成 [V2 校样](evidence/v2/source-map.svg)。使用 Inkscape 转为 PNG 并检查了栏边、蓝色空格标记与文字位置，SVG 额外保存精确有理数坐标。

## V3 · 按总行数收版

`foundry.py` 增加可选行数状态与强制断行之间的最小费用分配，并回溯给定总行数的整篇证明。无行数约束时继续使用原先的低维状态。`python -B foundry.py examples/press-note.txt --width 18 --lines 13 --json | python -B proof.py - --layout exact` 复现 [十三行校样](evidence/v3/thirteen-lines.svg)。自由排版 12 行代价 1699，13 行最低代价 2108，11 行无解，完整表包含 31 个可达行数。

`python -B frontier_experiment.py` 直接枚举整篇候选断点子集，独立核对 220 份文档的可达行数集合、374 个最低代价、逐个精确行数证明及 220 个不可达对照；其中 105 份文档允许多个行数。[实验原始汇总](evidence/v3/frontier.json) 固定种子 1626，包含校样的完整表。全部 12 个单元及集成测试使用 `python -B -m unittest -v` 运行。固定 21 格栏宽，将八词短语 “On the press room floor the ink dries” 周期取前 32、64、128 词，产生的可达行数分别为 26、51、101 个，当次运行约 0.01、0.03、0.12 秒；耗时随机器变化。

当前边界是等宽 ASCII、显式断点和硬分段；真实字体塑形与字典连字符仍在模型之外。整份文稿的穷举试验至多 14 个可选断点，实际 DP 对长文的资源开销随可达行数增加。V3 结果为负责人自验，前次独立评审结论适用于其审查的 V1。
