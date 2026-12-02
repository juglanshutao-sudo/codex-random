# 独立交付验收

评审人 `/root/review_method`。V1 提交 `ba9d16cb4f1a67469c55b3d39810a9ba49dac6e5`。Linux x86-64、CPython 3.12.14，从对应提交导出的目录运行。核对研究记录中真实 singledispatch、虚拟成员证明、事件来源和保存交接要求。

运行 `python -B tests.py -q`，7 项通过。实际执行 `python -B ledger.py diff examples/before.json examples/after.json -o /tmp/dispatch-review.json` 和 `python -B ledger.py show /tmp/dispatch-review.json --type Parcel`。8 个类型中 4 个变更、2 个稳定、各 1 个新增和移除。Parcel 的 Readable/Indexed 虚拟成员来源分别可追溯至 events[2] 及 events[5]，而名义 MRO 仍为 Parcel → object。Readable 的两个实现覆盖事件均可展开。另在自建合法清单上生成报告，破坏清单 JSON 后再写同一目标，返回 2，原报告逐字节保留。

**V1 高影响，待修复。** 运行 [独立原生对照](acceptance_check.py)，命令为 `python -B reviews/acceptance_check.py`。先设置无关 ABC A/B；依次定义 C(B,A)、D(A)、F(B)、G 及 Q(G,C)，在 D/F 上登记两个函数，再用 D.register(G)、F.register(G) 建立两个虚拟关系。上述操作在 CPython 均成功。原生工作函数处理 Q 时却抛出 Inconsistent hierarchy；G 能返回 D，D 直接命中，A 回退。删掉 Q 后，工具可正确保存其他三个查询。保留 Q 时，V1 diff 直接退出 1、打印 functools 栈，没有生成报告，也无法检查其他查询。其原因是动态合成的 C3 继承顺序不相容，与两个无关 ABC 的普通二选一歧义属于不同运行时结果。建议本次无法分派的类型保留运行时证据和候选，报告也保留同批其他可处理类型。待修复后重新运行同一脚本并打开结果。
