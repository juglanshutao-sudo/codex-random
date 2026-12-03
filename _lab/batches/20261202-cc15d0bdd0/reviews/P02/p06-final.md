# P02 终审 · 方法与实现

**通过。** /root/p06，2026-12-03。冻结 65143f9 全部 21 个文件 blob 核对一致，临时副本 /tmp/p06-final/P2，Python 3.12.14。

重跑 V1 反例 `python -B burst.py scan --payload abcdef --depths 2 3 --out OUT`，随后 `python -B report.py OUT` 重开两个 CSV 与 manifest。2,352 个试验中，报告首次反转 w=9，D=2 为 12/40、D=3 为 32/40。两向变化各 24 与 4 个起点，净增加 20。自定义非倍增深度已显示。默认 `python -B report.py evidence/run` 的 w=6 两行分别标出 93/251 和 176/251 无条件错交，及 93/93 和 176/176 条件错交，拒收 158 与 75。V1 两项意见均已落实。

另作预设 8 相位以外的验证，执行 `python -B alignment.py evidence/run --depths 1 2 --width 6 --period 2`。偶起点 126 个，错交 0→96；奇起点 125 个，93→80。按原起点比例的差为 (96+80−93)/251=83/251。再加 `--mass 0 1` 仅取奇相位，实得差 −13/125，说明对齐条件改变时确可逆转。执行 `python -B -m unittest -q`，6 项通过。阶段范围仍为固长帧、连续全翻转和已指定起点分布，未验证物理线路。签名 /root/p06。
