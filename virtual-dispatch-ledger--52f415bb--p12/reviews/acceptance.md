# 独立交付验收

评审人 `/root/review_method`。V1 提交 `ba9d16cb4f1a67469c55b3d39810a9ba49dac6e5`。Linux x86-64、CPython 3.12.14，从对应提交导出的目录运行。核对研究记录中真实 singledispatch、虚拟成员证明、事件来源和保存交接要求。

运行 `python -B tests.py -q`，7 项通过。实际执行 `python -B ledger.py diff examples/before.json examples/after.json -o /tmp/dispatch-review.json` 和 `python -B ledger.py show /tmp/dispatch-review.json --type Parcel`。8 个类型中 4 个变更、2 个稳定、各 1 个新增和移除。Parcel 的 Readable/Indexed 虚拟成员来源分别可追溯至 events[2] 及 events[5]，而名义 MRO 仍为 Parcel → object。Readable 的两个实现覆盖事件均可展开。另在自建合法清单上生成报告，破坏清单 JSON 后再写同一目标，返回 2，原报告逐字节保留。

**V1 高影响，待修复。** 运行 [独立原生对照](acceptance_check.py)，命令为 `python -B reviews/acceptance_check.py`。先设置无关 ABC A/B；依次定义 C(B,A)、D(A)、F(B)、G 及 Q(G,C)，在 D/F 上登记两个函数，再用 D.register(G)、F.register(G) 建立两个虚拟关系。上述操作在 CPython 均成功。原生工作函数处理 Q 时却抛出 Inconsistent hierarchy；G 能返回 D，D 直接命中，A 回退。删掉 Q 后，工具可正确保存其他三个查询。保留 Q 时，V1 diff 直接退出 1、打印 functools 栈，没有生成报告，也无法检查其他查询。其原因是动态合成的 C3 继承顺序不相容，与两个无关 ABC 的普通二选一歧义属于不同运行时结果。建议本次无法分派的类型保留运行时证据和候选，报告也保留同批其他可处理类型。待修复后重新运行同一脚本并打开结果。

## V3 独立复验通过

从 `e68f09a46df45e8a4c5f8e650f776915fa79e12d` 独立导出，完整 7 项旧测试通过。用 V1 的同一原生复现运行，diff 退出 0 并成功保存。重开后的 Q 为独立状态 inconsistent_hierarchy，候选 D、F、object；G 和 D 仍命中 D，A 使用默认 object。逐一调用 `show --type` 四次均可读取解释，原失败查询不再致使整场报告丢失。

另在原生 singledispatch 上按次序回放四个事件，每次后实际调用 Q；在新 CLI 的 `trace <新清单> Q` 内独立运行相同输入。原生序列为 object、object、object、D、Inconsistent hierarchy。新 trace 的变化行仅在事件 0、3、4 出现，分别给出初始默认、D.register(G) 导致 D 获胜，以及 F.register(G) 导致 C3 无法合并；两个仅登记实现的事件此前未改变 Q。事件编号和触发项均与真实调用一致。V3 在声明的 Python 显式类、虚拟成员及注册回放场景内通过。
