# P08 面团水温校准簿 · 独立最终复验通过

批次 20261202-b9067e688427。冻结提交 `cedc4a9d0b387adb4daa9f178be81a4c8c0ce69c`。初评原版、修订版本及测试数据均相互独立。本次实际操作使用修订版本的临时副本。

**P08-W1 普通液态水不可执行的工单已关闭，供应范围反算通过。**

使用已发布夏季法棍的一锅校准数据。在无供水输入、室粉种均 90°F、目标 77°F 的原场景，程序保留理论 15°F（−9.44444444°C），JSON 标为低于冰点，工单说明普通液水无法执行。输入可取 60–70°F 后，反算可达出缸范围 88.25–90.75°F，即 31.25–32.63888889°C，两个端点均可取。室温维持 90°F，把粉温/种温改作 66/67°F 后，模型要求 62°F 即 16.66666667°C，落入供水范围。CLI 在 °C、°F 分别经过冰点、沸点及两侧 0.25°F 的六个检查点；仅触及冰点的 20–32°F 水源被判无液态供水。完整备份在全新 SQLite 数据库恢复、再导出，内容相等。

另跑项目的极限测试，覆盖多个历史因子下交集仅有一个目标、没有交集、接触相变开端点等情形。液态范围假定常压清水，经验结果需实测验证。测试环境为命令行与临时账簿，未实际和面。[华氏工单](workflow-final-evidence/hot-F.txt) · [摄氏工单](workflow-final-evidence/hot-C.txt) · [反算 JSON](workflow-final-evidence/hot-F.json)

在报告目录执行 `python workflow-final-evidence/check.py /path/to/project /tmp/p08-new-run`，使用空的输出目录。另在项目临时副本执行 `python -B verify_limits.py`。两套检查均退出 0。[独立实测输出](workflow-final-evidence/independent-run.txt) · [项目场景重跑输出](workflow-final-evidence/suite-run.txt) · [初评](workflow.md)

签署：独立工作流评审者 `/root/review_workflows`。2026-12-03 UTC。复验范围内没有待修订的实质问题。
