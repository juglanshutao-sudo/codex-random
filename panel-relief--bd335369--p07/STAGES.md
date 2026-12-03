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

## V2 · 拼写失配在发布前可发现

按[独立评审](reviews/workflow-v1.md)构造单室输入 [school-check.json](samples/school-check.json)。本轮两队使用 U 和 V，原主席甲的回避填作 UU。修正前后用同一条命令 `python3 panel.py samples/school-check.json`，两次均保留甲、返回 0。V1 对 UU 没有提示，V2 在“发布前核对院校回避”列出 UU 与本轮 U、V，使裁判长能够判断是确属外校还是误录。[修正前输出](evidence/v2-before.txt) · [修正后输出](evidence/v2-after.txt)

新增可选 `school_ids` 登记表，校验队伍和裁判两端的院校引用。实测只登记 U、V 时写 UU 返回 2 并定位甲的字段；明确登记 UU 后可保留该非参赛校；将甲的回避更正为 U 后由乙担任主席。[三次原始结果](evidence/v2-registry.txt) · [13 项测试记录](evidence/v2-tests.txt)。限制是登记册仍依赖赛事人员维护，误指另一所真实院校需要人为核对。

## V3 · 连续缺席时以最近公布的修订表为准

参照 Tabbycat 可在既有编排上继续编辑和保存的工作流，补齐本工具的离线交接。V2 需要手工回填修订席位与出席情况，V3 生成可重新输入的底表，并提供单独的房间公布表。

同一 [原始底表](samples/two-calls.json) 先收到梁知请假，更新后再收到许嘉请假。V2 用原表叠加两次缺席得到的全轮变更为 3 人；这适合第一次修订尚未发布的情况。V3 已发布第一次修订后重开底表，第二次只需向罗菁发出新通知。两个流程最后的各室席位一致。[V2 以原表计算](evidence/v3-before.txt) · [保留第一版底表](evidence/v3-round-1.json) · [V3 第二次清单](evidence/v3-after.txt) · [参赛者用房间表](evidence/v3-notice.txt)

```sh
python3 panel.py samples/two-calls.json --absent 梁知 --absent 许嘉
python3 panel.py samples/two-calls.json --absent 梁知 --next-input > published-1.json
python3 panel.py published-1.json --absent 许嘉
python3 panel.py published-1.json --absent 许嘉 --notice
python3 test_panel.py
```

14 项测试通过，包括重开前一次修订后逐人名单、旧缺席与新缺席的区分、无解时不会输出底表与公布单、公布单中剔除内部说明及缺席/回避细节。[原始测试](evidence/v3-tests.txt)。发布、送达、回执与保管内部底表仍由现场工作人员完成。待独立终验。

## V4 · 新底表的大小须符合重开条件

独立终验发现一个 V3 缺陷：249839 字节的合法输入含 3000 个 80 字符外校 ID，更新梁知的到场状态和席位后，缩进 JSON 膨胀到 265435 字节。V3 导出返回 0，但追加许嘉缺席时读取失败。作者在改动前用同样的名单长度与代码规则复现，并增加两个恰在上限附近的真实 CLI 输入。此处记录作者修正与自验。

现在导出先在内存中对完整底表做 UTF-8 编码，按与读取端相同的 262144 字节上限核对；接近上限时移除缩进和空白，两端恰好相等时也可省略末尾换行。不再容纳时，返回 2 并只向标准错误输出诊断。不会为适配容量丢弃院校或人员。普通小底表继续使用原先的可读缩进格式。

| 输入字节数 | V3 实测 | V4 实测 |
| --- | --- | --- |
| 249839 | 导出 265435 B；重开退出 2 | 导出 249841 B；重开退出 0，再来电仅需通知罗菁。 |
| 262143 | 导出 278484 B；重开退出 2 | 导出恰好 262144 B；重开退出 0，再来电仅需通知罗菁。 |
| 262144 | 导出 278485 B；重开退出 2 | 紧凑编码需 262145 B，导出退出 2，标准输出 0 B。 |

运行 `python3 evidence/export_size.py` 逐个生成原始输入，实跑导出并通过标准输入重新交给 CLI。该程序也接受待测版本的 panel.py 路径，便于独立比较。在失败边界核验退出码、空标准输出及诊断；成功边界逐项比对学校名册并核对第二轮通知。15 项回归均通过。Shell 重定向到原文件会由 shell 预先清空文件，操作时应使用新路径。[V3 原始结果](evidence/v4-before.txt) · [V4 原始结果](evidence/v4-after.txt) · [作者自验](evidence/v4-tests.txt)
