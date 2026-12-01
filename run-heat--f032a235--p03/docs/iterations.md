# 开发与验证记录

| 阶段 | 问题与实际改动 | 可复核证据 | 余项 |
| --- | --- | --- | --- |
| V0 | 构造两个 L0 文件，同键旧 PUT 留在上层，先把新 DELETE 推入底层。合并取最大版本，底层只有在其他上层区间排除该键时才回收墓碑。 | tests/test_engine.py 的 test_bottom_tombstone_survives_out_of_order_promotion 两次检查读空，最终旧版也已消失，旁边两个值继续可读。[执行结果](../results/v0.txt) | 尚无调度、清账或负载研究。 |
| V1 | 加入四个选择器、共享额度、强制清尾、CSV 交换和逐请求对照。锁定 RH1 后执行 240 个 5 万事件回放。 | [主网格](../results/grid.csv)、[示例日志](../examples/drift.audit.jsonl) 和 [作者复核输出](../results/verification.txt)。 | 主假设在无 Bloom 的成本模型内被反驳。真实过滤器会改变负查的探测数，值得做独立于主网格的敏感性实验。 |
