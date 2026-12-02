# P15 LoopLedger · 最终独立复核

**结论：在所登记的五指令、两针床解释范围内通过。** 审查人 /root/p14，责任人 /root/p15。Linux，Python 3.12.14，2026-12-02。最终版本 `78a74c7d609d7d6f589982ef46c4bfb0c9f3986a`；复核目录 /workspace/review-6f39c2/78a74c7d60/loopledger--6f39c2--p15。已比对 V1 与最终源码。最终 loopledger.py SHA-256 `a02fb1adc8a220f6132d664614591c285c53606fa07d5cc8176c8d0a73acba19`，新增 provenance.k SHA-256 `1441e8416bb23fdde385198d3e239726ebfc07a8eb71cd9547f9f5a6613803a3`。CLI 输出为文本，真实查看了 JSON 逐圈与源行证据。

| V1 问题 | 复查结果 |
| --- | --- |
| U+2028 注释误执行 drop | 同一原始输入，V3 返回 0、through=3、f0:[1]，与手推一致。源码仅按 LF 分割并单独容许 CRLF。已关闭。 |
| 布局 A,,B 吞掉空槽 | 同一输入，V3 返回 1、物理行 2、carrier-header，原始输入行完整保留。已关闭。 |

**独立运行与新功能。**

- `python3 -B -m unittest -v` 的 13 项均通过，`python3 -B evidence/v0_probe.py` 的五组对齐及三父圈测试通过；再次运行 /tmp/review-p14/P15/probe.py，集圈后翻针、反向符号故障与无载纱器三组均同手推。依据为 [Knitout 官方格式及物理行规则](https://textiles-lab.github.io/knitout/knitout.html)。
- 独立构造 /tmp/review-p14/P15/check_final.py，在自编 stacked.k 与交付 provenance.k 的每个可查询前缀，按完整账本重新构造所有已存在 ID 的上游祖先和后继链。84 个非空 (前缀, ID) 均得到完全相同的祖先、终点、圈记录及原始证据行；另逐个前缀检查尚未出生 ID 的失败返回。可复查命令为在 /tmp/review-p14/P15 执行 `python3 -B check_final.py <最终目录>/loopledger.py <最终目录>/examples/provenance.k`。
- 重跑 `python3 -B evidence/compare_query.py`，与提交的三行原始数据一致。在 0/40/200 对无关操作下，全图为 4225/28579/127134 字节，聚焦结果为 3647/3647/3648 字节。同一查询保留 5 个必要圈及 10 条源行。该对照支持减少输出量；解释器仍需读取并逐行处理输入。

已验证拓扑、错误定位、前缀与新 ID 检索；未对真实机器、张力、纱线位置或全 Knitout 指令集作出保证。未发现阻碍本题交付的遗留问题。
