# P08 独立工作流评审 · V1 需修订

批次 20261202-b9067e688427，冻结提交 bc898a02397504725edfb250c4d0876a0bd3454b。通过真实 CLI 分多次启动、创建数据库并重新打开，工作数据都在临时目录。项目入口为命令行，评审直接读文字工单和 JSON。

**高优先级：温暖厨房的普通读数会生成无法作为普通液态水执行的工单。** 导入 examples/published.json 后执行 `python mixwater.py --book book.sqlite plan summer-baguettes --unit F --room 90 --flour 90 --preferment 90 --target 77`。建议栏输出 15°F（约 −9.44°C），退出成功。数学结果吻合 4×77−90−90−90−23。工单给出样本外推提示，却未说明在普通厨房条件下这一要求低于清水冰点；对应 JSON 只有历史、外推及空的用户供水范围。交给配料人员时，会把数学结果读成可直接量取的水。V2 保留原始计算值，将液态水物理可行性独立显示于工单和 JSON，提示先调整原料或目标后重算。V3 复验 °C/°F 等价情况及冰点边界、给定供水范围与结论同时存在时的显示。[原始工单](workflow-evidence/hot-kitchen-ticket.txt) · [同一结果的 JSON](workflow-evidence/hot-kitchen-plan.json)

**公开试拌、跨单位和恢复。** 取 King Arthur Baking 作者实际报道的室温 73°F、粉温 73°F、poolish 76°F、水 67°F、出缸 78°F，CLI 独立数据库还原 23 Δ°F。把下次目标设为 77°F，结果为 63°F，可取水为 60–70°F 时判为范围内。直揉测试在新工艺记录独立构造的一锅：74°F、72°F、水 58°F、出缸 76°F。在另一次进程改用摄氏计划，得到 14.44444444°C、摩擦因子 13.33333333 Δ°C，并指出低于 15°C 的供水下限。漏传种温返回 2 并指出缺少字段；完整 JSON 导出后导入另一 SQLite 文件，再导出内容相等。公开作者提醒同类工艺下使用历史数据、观察量和搅拌方式；该公开锅只有一个样本，不能据此声称新厨房具有相同误差。[实测工单](workflow-evidence/reported-plan.json) · [命令输出](workflow-evidence/run.txt) · [作者的原始试拌](https://www.kingarthurbaking.com/blog/2018/08/27/determining-the-friction-factor-in-baking)

复验命令为 `python workflow-evidence/cli-check.py /path/to/mixwater-log /tmp/p08-v1-review`。使用 Python 3.9+、标准库 sqlite3 和空的输出目录。
