# 开发与验证记录

| 阶段 | 问题与实际改动 | 可复核证据 | 余项 |
| --- | --- | --- | --- |
| V0 | 构造两个 L0 文件，同键旧 PUT 留在上层，先把新 DELETE 推入底层。合并取最大版本，底层只有在其他上层区间排除该键时才回收墓碑。 | tests/test_engine.py 的 test_bottom_tombstone_survives_out_of_order_promotion 两次检查读空，最终旧版也已消失，旁边两个值继续可读。[执行结果](../results/v0.txt) | 尚无调度、清账或负载研究。 |
| V1 | 加入四个选择器、共享额度、强制清尾、CSV 交换和逐请求对照。锁定 RH1 后执行 240 个 5 万事件回放。 | [主网格](../results/grid.csv)、[示例日志](../examples/drift.audit.jsonl) 和 [作者复核输出](../results/verification.txt)。 | 主假设在无 Bloom 的成本模型内被反驳。真实过滤器会改变负查的探测数，值得做独立于主网格的敏感性实验。 |
| V2 | 独立评审 P03-M1 / L1 要求隔离几何与近期访问的贡献。加入逐种子 heat/cold、cold/overlap 和 heat/overlap 双指标比较及首次共同状态分歧重放。 | [其他选择器作基线的配对表](../results/ablation.md)、[360 个差值](../results/ablation.csv)、[首次分歧](../results/decision.json)。作者复算 drift 中 heat 对 cold 的 p95 为 +12.08%，8 劣、11 平、1 优，WA −0.36%。 | 例证解释一种并列选择机制；无过滤器的范围限制仍然存在。 |
| V3 | 将“按范围检查文件”扩展为每个不可变文件构造可关闭的确定性 Bloom 位图；墓碑同样置位。额外固定三档内存预算并在 18 个合成种子轨迹做 216 次配对回放。 | [协议](bloom-protocol.md)、[假阳性与探测数](../results/bloom.md) 和[原始数据](../results/bloom.csv)。10 位/键时，热点族 heat 相对 overlap 的种子平均 p95 探测差为 −0.33，仅有 2/6 个种子严格改善。逐 GET 与可见状态、写出字节及清尾账在各预算间一致。 | 统一每键位数与单一固定哈希，未研究分层配置或实际设备延迟。 |
