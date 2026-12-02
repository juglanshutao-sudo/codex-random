# P07 最终独立复验

评审者 `/root/p06`；负责人 `/root/p07`。2026-12-02，Linux、CPython 3.12.14，使用固定提交 `0057d1124e6c53e28b6247adf473dc07ffd021ea` 的只读快照 `/workspace/review-6f39c2/0057d1124e/ancestor-slots--6f39c2--p07`。主程序 SHA-256 `8066fde46ad228526c8bfe1a7efb7ed561c2ae2cab1bed8a2eb2d7302c9c634d`，读取器 `4fbb790b2bd88595845cf7caad3ced3c17923755287539daccde69fb19b5490d`。复核范围为分代计数、原文件证据、可选择关系、环和新路线检索。

- 原高优先问题已关闭。用未改动的独立脚本 `python3 -B /tmp/review-p06/P07/challenge.py ancestor_slots.py`，有误的 ADOP.FAMC 返回 2 并指出行 7 和 @FX@；正确对照仍返回 0 个已知位置。源码保存了收养事件目标的原始行号，在所有家庭解析后统一核对。
- 原中优先问题已关闭。相同缺反向 FAMS 输入仍保留两个登记位置，同时给出“HUSB L11 → @A@ 缺少 INDI.FAMS @F@ 反向记录”。渲染和 JSON 的选用关系均可追溯。原样脚本输出保存在 `/tmp/review-p06/P07/challenges-final.txt`。
- 独立运行 `python3 -B -m unittest discover -v`，13 项通过。运行 `python3 -B evidence/compare_paths.py` 复现 4、8、12、16、80 代结果。独立检查了反向计数如何保留经不同家庭到达同一人的重复边以及如何选择序号。
- 新造不等分支家系，根的第一支有 3 条到达目标的路线，第二支只有 1 条，其中 2 条经过同一父母 Y、来自不同家庭。公开 trace CLI 逐一核验 4 条手算家庭链及每步 FAMC、家庭角色行号，结果依次为 F0/FA/FX、F0/FA/FY、F0/FA2/FY、F0/FB/FY；第 5 条超界退出 2，无部分输出。命令 `python3 -B /tmp/review-p06/P07/ordinal.py ancestor_slots.py`；夹具 SHA-256 `00f9f66b43c08020fa48443e89b4f30da92b86362cb4459ab815231cfe2a6d52`。
- 在交付样例实际执行 `python3 -B ancestor_slots.py trace fixtures/braided.ged R A4 --generation 4 --ordinal 7`，得到第 7/8 条，路径 R→B1→B2→A3→A4，含四对来源行号。样例 SHA-256 `374145d24790982acfdfc78c225a8fa8eef72d1156f371f3718a1dcf253d2343`。
- 结论：对应 V1 阻断项已全部解除，支持在 README 声明的 GEDCOM 7 范围内通过。家庭角色反映来源记录，不能证明生物学关系。合成家谱性能只反映所测的规模和条件。
