# 目标与阶段记录

## V0 · 先证明有必要联合修补

目标是在最小输入上验证“只找能坐空席的替补”会漏解。两室各一个主席，A 房原席缺席，待命丙只能去 B，原 B 主席可去两室。运行 `python3 evidence/v0.py`。直接补缺候选为零，穷举两种安排发现一张合法表。原始结果见 [v0.txt](evidence/v0.txt)。这一阶段未涉及三人组内互斥。

## V1 · 完整单轮离线流程

实现 JSON 原公布表、当轮出席及临时覆盖、院校/队伍/裁判互斥、整组生成、预算内联合搜索、逐人清单、无解排障及可保存的两种输出。已验证原席不受双翼左右位置影响，已缺席退出独立呈现。

| 实际运行 | 观察与原始结果 |
| --- | --- |
| `python3 panel.py samples/cross-room.json` | 联合修补通知两人，一个历史重复，零升降任。无直接候补。[原始文本](evidence/demo.txt) |
| `python3 panel.py samples/cross-room.json --json` | 保存同一修补的结构化结果。[原始 JSON](evidence/demo.json) |
| `python3 panel.py samples/wwdc-r1.json --absent 1-C` | 六席中换两名到场人员，接任者不能与 1-P1 同室，涉及两间房。[原始文本](evidence/wwdc-repair.txt) |
| `python3 panel.py samples/shared-chair.json` | 两室各一组，均须顾云；返回 3，无全轮表。[原始文本](evidence/shortage.txt) |
| `python3 test_panel.py` | 12 项通过，含 80 个固定种子全排列对照、同校/显式队伍回避、组内互斥、候选短缺、预算与确定平局。[原始测试](evidence/v1-tests.txt) |

剩余限制为小规模、原表必须完整以及调用人核实未登记的资格和冲突。未在真实赛事现场操作。本阶段等待独立审查，由主写者记录冻结提交并安排审查；V2/V3 的实质改动将基于反馈记录。
