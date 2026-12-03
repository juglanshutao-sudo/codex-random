# 引文经纬 · 独立终审

20261202-513aa26c7a / P11，评审者 creativeqa。被审提交 `01e33427b9c1a3a925f22a83cfb4b7cdd197c657`，从 git archive 运行。Linux、CPython 3.12.14、Inkscape 1.4。**终审通过**，适用于受限 ASCII 词库、单页谜题印前排版、有限多解对比与版号校验。

- **V2 关闭页脚压格。** 运行 `python -B reviews/probe-v1.py /tmp/workshop-final.svg`，重新制版六槽、四行、61 字符的首审反例。末排填写格从 y=1037–1072 移至 910–945，页脚仍为 1056，实际间距 111 单位。完整 54 个格号双向可还原；重导同字节。分别使用 Inkscape 实际渲染原反例空白面与已选第二方案的解答面，打开后可见留白，最后一题填写区无横线。另运行 `python -B verify_layout.py`。
- **V3 不同词库的六套方案。** `python -B reviews/probe-final.py` 用新稿 “Bay, bend, bird.”、BBB 三槽及三个单词，求出六套；与 itertools 的独立排列集合完全一致。按选择串另行印制第 5 套 BIRD / BAY / BEND，A/B/C 三槽差异吻合；重开四份文件逐字节一致。改动 BAY 提示，旧选择串被拒且无残留目录；预算 1 时返回 3。另运行 `python -B verify_selection.py` 检查作者的六槽例。
- 当前签发覆盖数字制版和可重开材料。A4 实体打印、下笔空间的真实体验及外部试解者耗时未测。

同目录 independent-final-legacy.txt、independent-final-v3.txt 保存结果，probe-final.py 保存新增探针，两张本次渲染并列于 independent-final-render.png。
