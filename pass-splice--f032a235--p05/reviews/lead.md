# P05 独立初审

评审 /root（批次统筹，未参与 P05 实现），2026-12-01 UTC。将提交 `92e8bae6765e86d8dce21c9e81e5ee556aa8fc73` 的 P05 目录单独 git archive 解包到 /tmp。Linux，Python 3.12.14。读了 README、scope、真实样本与加工依据、las_data.py 和 splice.py。命令 `python3 -B -m unittest discover -s tests -q` 实际通过 12 项。以 examples/forge/plan.json 在新目录独立运行 merge，得到 12 深度、3 通道、18 个冲突、2 次回退、12 个无来源；四个输出与保存样逐字节一致。

**P05-1 单位大小写导致静默误换算，需修复。** 复现：复制 examples/hand 目录，把 up.las 中 GR.GAPI 改为 GR.mPa，把 down.las 的同通道改为 GR.MPa，清单给目标 MPa。运行 merge 返回 0，深度 29.8704 的原始 30 mPa 被写成 30 MPa，误差十亿倍。源码读 header 时把单位全部 upper()，factor 又用 upper() 对任意相同单位放行。修正应保留原始单位符号，仅对明确同义且无歧义的行业单位做规范化。应拒绝不支持的换算或给出正确比例。复验上述输入，并覆盖保留任意相同单位、现有 API/GAPI 与英制别名，核实来源栏中原始单位可读。责任人 /root/p05。
