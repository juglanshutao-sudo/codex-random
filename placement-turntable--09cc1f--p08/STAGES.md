# 实施与证据

| 阶段 | 目标与实做 | 验证命令及实际结果 | 仍待处理 |
|---|---|---|---|
| V0 核心验证 | 创建双面三点 PCB，从同一参考板以原生工具分别导出普通与底面 X 取负的 CSV。以方向向量解算 10° 和 37.5° 底面角。 | KiCad CLI 9.0.2，`sh examples/export_native.sh` 成功生成三份。随后 `python3 examples/v0_probe.py` 逐行对照手算，六行符合预期。[结果](evidence/v0.txt) | 实现配置、修正、轨迹和导出。 |
| V1 完整流程 | 提供纯标准库预览与目录级导出。保存独立视角、原点、规则优先级和逐颗向量。 | `python3 turntable.py examples/mm.csv examples/profile.json --out evidence/demo` 写出三颗。D3 为 52.5°，R2 为 350°，R1 为 10°。`python3 -B -m unittest discover -s tests -v` 8/8 通过，包含重新调用 KiCad、全量 CLI 错误拒绝和输出重读。[原始日志](evidence/tests.txt) | 待独立审核与复验。样板展示的是已知配置，真实订单需在供应商预览中验证零向。 |

## V2 · 错写位号的交付拦截

作者复现独立评审提出的 D33 拼写错误，原版静默生成三颗的 CPL。现行入口在预览及导出时逐项点名，默认导出在发布目录之前拒绝未匹配规则。对需要跨板复用的配置增加可重复的精确键确认，并将确认写入轨迹。相同 D33 在预览、默认交付、按名称确认三种流程分别返回 0、2、0，仅第三种产生 CPL。[修正前](evidence/v2/before.txt) · [修正后](evidence/v2/after.txt) · [当阶段 9 项 CLI 回归](evidence/v2/tests.txt)

## V3 · 固定参照校核与原生错误恢复

V1、V2 均可生成符合语法但误声明底面轴向的 CPL。新增 `--checkpoints` 读取独立手算或样板来源与给定容差，以最终 CPL 读数检查位置距离、带符号最短角差以及层别。参照固定，任何单点失败均停止本次交付。实际生产使用的供应商器件库约定须自行提供参照，当前仓库仅验证原创样板与 2023 年公开案例。

实际运行 `python3 -B examples/verify_native.py <新目录>`，KiCad CLI 9.0.2 导出普通毫米、底面 X 取负和英寸三份 CSV。底面 X 误报时 R2/D3 分别偏 14/12 mm，角度视角误报时偏 +20/−105°，两次均退出 2 且无交付目录。正确声明后同路径返回 0、三点通过，产物与保存的示例一致。[实跑记录](evidence/v3/native-recovery.txt) · [交付轨迹](evidence/v3/verified/trace.json)

`python3 -B -m unittest discover -s tests -v` 实跑 12/12 通过，含英寸量化、层别、缺点、空集、重复点、跨零方向及精确容差边界。[测试日志](evidence/v3/tests.txt) 当前源码等待作者以外的独立复验。
