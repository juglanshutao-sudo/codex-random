# 实施与证据

| 阶段 | 目标与实做 | 验证命令及实际结果 | 仍待处理 |
|---|---|---|---|
| V0 核心验证 | 创建双面三点 PCB，从同一参考板以原生工具分别导出普通与底面 X 取负的 CSV。以方向向量解算 10° 和 37.5° 底面角。 | KiCad CLI 9.0.2，`sh examples/export_native.sh` 成功生成三份。随后 `python3 examples/v0_probe.py` 逐行对照手算，六行符合预期。[结果](evidence/v0.txt) | 实现配置、修正、轨迹和导出。 |
| V1 完整流程 | 提供纯标准库预览与目录级导出。保存独立视角、原点、规则优先级和逐颗向量。 | `python3 turntable.py examples/mm.csv examples/profile.json --out evidence/demo` 写出三颗。D3 为 52.5°，R2 为 350°，R1 为 10°。`python3 -B -m unittest discover -s tests -v` 8/8 通过，包含重新调用 KiCad、全量 CLI 错误拒绝和输出重读。[原始日志](evidence/tests.txt) | 待独立审核与复验。样板展示的是已知配置，真实订单需在供应商预览中验证零向。 |
