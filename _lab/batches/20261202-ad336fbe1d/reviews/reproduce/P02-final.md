# P02 端点余量 · 独立终审通过

批次 20261202-ad336fbe1d，项目 endpoint-ledger--ad33--p02。署名 /root/reproduce（独立复现代理），集合基线 b5ef4f8b90f353c5c1b2fd6f88bb3719aad8b234，初审 2659bff9。Linux x86_64，CPython 3.12.14、binary64，另用 mpmath 1.3.0 的 90 位、110 位十进制算术。基线文件身份见 [清单](final-tree.txt)。

接受条件为相同预算下关闭近端峰的单侧坐标丢失，误差包围及停机分类能经独立高精度检验，保留窄内峰误停反例。对第一轮 12 组左右镜像、1/8/64 个 2⁻⁵³ 的端距、两种峰宽，各 16,385 点重放；距右端一个单位、宽 10⁻¹⁵ 的误差从 0.0019715 降至约 1.1×10⁻¹⁶，12 组最坏为 1.75×10⁻¹⁴。多项式 1/6 在容差 10⁻²⁰ 的层差为零，其约 9.25×10⁻¹⁸ 的真误差被正确标为误停。

运行 `python -B -m unittest -v test_ledger`（14 项）、`python -B study.py --outdir replay`、`python -B boundary_cases.py`、`python -B peak_phase.py --outdir replay`。38 组研究、649 个逐层记录、7 组分段摘要、126 条分段逐层记录及 V2 边界原始值均与归档一致。另测 5 个非原相位中心（含距两端 2⁻⁴⁶、0.003717、0.37、0.999733），各 3 宽度（10⁻¹⁵、10⁻¹⁰、0.43）和两种布局；用 110 位 atan 闭式逐层复核，30 条收敛历程的每个误差均落于输出的上下界且目标判定正确。15 组分段路径在 4,098 次预算的末层最坏误差 7.98×10⁻¹⁶。

这些证据支持所测函数与网格。分段比较要求给定峰中心，不能据以推断未知峰检测率；严格参考区间与容差重叠时，程序允许报告不确定。未发现尚未关闭的重要问题。[原反例终审数值](p02-final-independent.json) · [新增独立实验](final-probes.json) · [复现日志](p02-final-replay.log) · [原表逐项核对](final-comparison.txt)。可重放 `python -B independent.py CLEAN_PARENT p02` 与 `python -B final_probes.py CLEAN_PARENT`。
