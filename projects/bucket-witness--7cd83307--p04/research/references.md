# 方法依据与现有工作的比较

| 原始材料及阅读位置 | 材料中的做法 | 本实验采取的比较与边界 |
|---|---|---|
| Pagh & Rodler, *Cuckoo Hashing*, §3，插入伪码及 §3.1.1 | 新键从第一张表开始，碰撞后交替踢出，达到 MaxLoop 后用新哈希函数重新开始。文中区分无限循环与有限截断。 | 保留固定候选对，停止时归还所有暂时移走的键，随后寻找可行证书。实验先检查两个空位，冲突后由独立随机侧决定起点；此处预算以单次踢出计，不能直接等同于原文每轮最多两次交换。 [BRICS 技术报告](https://www.brics.dk/RS/01/32/BRICS-RS-01-32.pdf) |
| Devroye & Morin, *Cuckoo Hashing: Further Analysis*, “The cuckoo graph” | 把键视为二部多重图的边，落点为顶点，每个连通分量边多于点就无法放下全部的键。分析针对独立均匀的两表模型。 | 离线构造将生成树边配给子节点，将额外一条边配给根，从而在分量上恰好放下 min(边数, 顶点数) 个键；多余边形成精确缺额。指数分析及渐近概率界不作为有限样本的实验结论。 [作者全文](https://luc.devroye.org/cuckoo.pdf) |
| libcuckoo, *cuckoohash_map.hh*, slot_search / cuckoopath_search / cuckoopath_move | 实际实现从两个候选桶广搜有限深度的迁移路径，移动时要重新验证并发状态，插入可触发扩容。 | 提供直接的工程参照。在线对照从两端同时搜索并沿最短增广路移动。我们的表单线程、每桶一格，限制仅加在踢出基线；逻辑槽访问数不能推断 libcuckoo 的锁开销、缓存代价或吞吐。 [项目源码](https://github.com/efficient/libcuckoo/blob/e355176afb3124cced9ca57b2468c2d5a184227f/libcuckoo/cuckoohash_map.hh) |

工作流依据来自原始实现中的失败返回、重试与扩容路径。用真实 trace 替换随机键、区分一次截断和候选图不可行，是本项目据此提出的诊断用途。当前证据来自模型、输入示例和可重放试验，尚无使用者访谈或线上业务样本。
