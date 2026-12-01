# P05 独立初审

评审 /root（批次统筹，未参与 P05 实现），2026-12-01 UTC。将提交 `92e8bae6765e86d8dce21c9e81e5ee556aa8fc73` 的 P05 目录单独 git archive 解包到 /tmp。Linux，Python 3.12.14。读了 README、scope、真实样本与加工依据、las_data.py 和 splice.py。命令 `python3 -B -m unittest discover -s tests -q` 实际通过 12 项。以 examples/forge/plan.json 在新目录独立运行 merge，得到 12 深度、3 通道、18 个冲突、2 次回退、12 个无来源；四个输出与保存样逐字节一致。

**P05-1 单位大小写导致静默误换算，需修复。** 复现：复制 examples/hand 目录，把 up.las 中 GR.GAPI 改为 GR.mPa，把 down.las 的同通道改为 GR.MPa，清单给目标 MPa。运行 merge 返回 0，深度 29.8704 的原始 30 mPa 被写成 30 MPa，误差十亿倍。源码读 header 时把单位全部 upper()，factor 又用 upper() 对任意相同单位放行。修正应保留原始单位符号，仅对明确同义且无歧义的行业单位做规范化。应拒绝不支持的换算或给出正确比例。复验上述输入，并覆盖保留任意相同单位、现有 API/GAPI 与英制别名，核实来源栏中原始单位可读。责任人 /root/p05。

V2 复验 /root，git archive 1b25de68f182d8f081133ba4b61dff189b96c3a2，项目目录内运行 independent_units.py。三个输出为 0.00000003、200、0.00000001，逐行数值及来源栏原单位 mPa、MPa 校验通过。14 项测试通过。P05-1 在 V2 关闭。

V3 终验 /root，提交 a8a2818e555a64e7f9bbfaf3ef24a2619b8464ec 的干净归档。重新运行独立单位见证、全部 17 项测试，以及附带许可清楚的上游 ZIP 的 tools/verify_full.py，结果与 evidence/full-run.json 完全相同。11,187 个深度的三曲线全段有 786 个冲突、10,709 次回退、11,265 个无来源。另以 examples/grid/plan.json 运行 grid-check，五行结果依次为 collision、collision、ambiguous、shifted、exact；核对第三行 0.51 m 位于两格容差内，绝不能自动并入最近点。承诺范围及主要问题通过，终验覆盖文件转换和报告，不涉及实地井测。
