# P08 V3 独立终验 · 通过

2026-12-02 02:17 UTC，任务 /root/exchange_finish。git archive 62390447a2de5d5b5135c5eebf6f709385af9798 fixture-peel--f032a235--p08 后在 /tmp/xrfinal/08 独立运行。Linux 6.18.64，Python 3.12.14、NumPy。

- 复用初审外部脚本 python /workspace/scratch/f032-reviews/P08/probe_matched.py /tmp/xrfinal/08。3/3 points recovered，退出 0；含零 S21 在内的三个点与手算四元素的最大绝对误差逐点均为 5.551115123125783e-17。原先只有 1/3 点通过。复杂非互易十点基准经 CLI 重建，用独立 numpy.loadtxt 读取输出/预期的复数列，10/10 成功，最大 DUT 误差 2.220446049250313e-16。README 的 5.98e-16 为旧求解器实测，现报告的重新测量略小。python -m unittest -q 为 8 项通过，含不可逆夹具拒绝。
- 打开两次运行输出的 summary.json。同一路径的 measured 文件增加一个 S22 虚部后，重新计算三份输入原字节 SHA-256 均与第二份摘要相符；两次摘要中只变 measured 指纹，频点、首末频率仍为 3、1 Hz、3 Hz。
- 针对 V3 噪声增益，在匹配夹具 a=0.22、b=0.03 情形，独立对测量 S22 添加 i×1e-8，分别通过完整 CLI 求解；读回两份 DUT，求第一点 Frobenius 差/1e-8=1111.1111111111113，与 1/b²=1111.111111111111 对齐。设 --max-noise-gain 100 后三点都报失败并保留原因，无 DUT 文件。十点复杂基准设阈值 2.2，退出 3，dut-valid-only.s2p 恰含 1–7 GHz，后三点剔除。python examples/check_sensitivity.py 的十个复数基准逐点中心差分相对差均低于 6e-11。
- 实验覆盖数值链路和输出制品。指标描述固定夹具、小扰动的局部增益；没有物理台架、校准误差或重复装夹测量。
