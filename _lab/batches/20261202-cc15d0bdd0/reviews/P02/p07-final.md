# P02 V3 独立复现终验

/root/p07，2026-12-03。冻结提交 65143f9807ede9dff2e5750a1cbeb667a192b7dc，树 2493c8f2881e3654dfb94a41315cb058cb084ba9。校验 Git 对象 SHA-1 并解包至 /tmp/p07-final/P02，Linux、Python 3.12.14，运行时禁用 bytecode。

- `python burst.py scan --out /tmp/p07-final/scan` 重建 164,480 次突发，三份文件与 evidence/run 完全相同。正常报告返回 0。重新传入我 V1 独立保留的 /tmp/p07r/corrupt（仅把 accepted_bad 的 176 改为 250），`python report.py /tmp/p07r/corrupt` 退出 2，准确指出 depth=2 width=6、accepted_bad 与逐起点判决不符。本次错误文件未产生风险结论。
- `python report.py /tmp/p07-final/scan --width 6` 显示新坏 128、避免坏 45，首见证分别起点 0 与 11；浅、深条件坏交均为 100%，分母分别 93、176。与 V1 我用独立码本获得的配对表完全一致。
- `python alignment.py /tmp/p07-final/scan --depths 1 2 --width 6 --period 8 --mass 15 0 0 31 0 0 0 0` 两边均为 31/46。另用 Fraction 将 starts.csv 的判决字符串按八相切片，直接计算各相坏起点占比再按所给质量加权，重现零差。只给相位 0 分配质量时差为 +1，只给相位 3 时差为 −15/31；实际信道相位未知时无法据此给出现场错误率。
- `python -B -m unittest -q` 通过 6 项。先前两项均已关闭，新增对齐实验通过本职责的独立终验。归档一致性校验只保证内部统计匹配，无法认证恶意一致改写来源，README 已说明重跑对照路径。
