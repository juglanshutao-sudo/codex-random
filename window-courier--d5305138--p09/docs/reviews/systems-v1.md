# P09 独立 V1 初审 · 历史完成摘要与证据缺口

Reviewer：`/root/review_systems`；role：`ordinary`；`implementation_participation=false`。本摘要由原实际评审者续写，未参与实现、未修改产品或作者产物。

**历史初审结论为 pass；当前证据状态为 unable_to_verify。** 这两个字段用途不同：此前初审确实执行完成并向根代理交接通过，但第二次实际文件系统丢失发生在新报告、独立脚本和 raw 日志远端保存之前。那些新文件现已丢失，本摘要不能替代原始日志，也不把记忆中的结果冒充当前可复查的执行。最终 P09 V3 需要针对新固定提交全量独立复验。

## 历史审查绑定

| 字段 | 初审时记录的值 |
| --- | --- |
| reviewed_commit | `232a981f5040e809bd32fcb35ebc4169e627021e` |
| reviewed_tree | `0475a40ffa131bdde32760404586240d02a10de7` |
| reviewed_source_sha256 | `43482603f8c00feb61078d661a02f343809bf3848edbbc04765e66fd3147771e` |

以上来自原评审当时独立重算与交接记录，不声称本轮仍可取得该本地提交或原 raw 日志。恢复中的当前远端附件状态由根代理另行确认；本摘要不把尚不完整的远端树冒称与历史全树相等。

## 已实际完成、但新 raw 证据遗失的初审内容

此前逐项阅读了 config、wire、protocol、simulation、faults、bundle、oracle、CLI、render、测试和协议手册，并在读作者视觉说明前打开实际 preview。真实 CLI 使用原创 93 字节二进制（字节公式 `(i*i+17*i)%256`），M=4、W=2、chunk=3，通过多次回绕和确定性随机丢包/复制/损坏完成精确恢复；保存、verify 外部 original、strict replay、inspect、SVG XML 导出和隔离安装均实际运行。

独立检查曾覆盖：有限 M=2/epochbits=1 的 3 DATA+FIN 成功、再多一个 DATA 超出全部有限标识容量而拒绝；同时丢最后 DATA ACK、第一次 FIN 和第一次 FIN ACK 后通过重传完成；TTL 边界上的到达与过期顺序、持续超过 TTL 的不完成；空输入 FIN-only；原 unsafe seq-only 旧 DATA/ACK 跨回绕分别造成错误字节或漏字节，而 epoch 对照恢复正确；故意篡改实际 decision wire 或追加 decision、重算外层 manifest 摘要后，严格 replay 仍拒绝。

独立原字节 oracle 没有把产品自身 `ok` 当真值：曾比较完整 bytes、base64 交付流、连续偏移、唯一可见 epoch/seq 交付，并以 struct/zlib 独立解析实际 wire 和 CRC。多个有限序号/窗口/RTO/seed 条件用于核对重传去重不变量。实际运行过既有测试及离线安装，未观察 Important/Critical 产品问题。

这些都是原评审执行事实的历史说明。本摘要**不创建 commands.json、通过日志、oracle 矩阵或截图的虚构副本，不将此前通过数作为当前可核验计数**。本轮到此只恢复审查说明，没有重新执行 P09 CLI。原作者可以据此继续 V3，但最终通过必须由新版本上的新独立证据支持。

## 有据的 V3 深化方向

初审的实际 unsafe 旧帧反例和保存/重放流程提供了实质方向：固定输入和协议配置，对故障见证做缩减；每个候选必须真实重跑状态机并用独立原字节 oracle 判断，保留明确的失败类别。unknown 或预算不足不能计作失败；不改线格式/有限 epoch 语义、不改输入以制造更短见证。若只证明局部 1-minimal，必须明确如此，保存原 bundle 并提供可重开的缩减证书/核验流程。

## 最终复验必须重新建立的证据

V3 时重新固定 commit/tree/canonical source hash，实际 CLI 端到端、原 payload 的独立字节核对、有限 epoch 重用拒绝、末 ACK/FIN 丢失、TTL、unsafe 老 DATA/ACK 对照、篡改 replay 拒绝、安装及新增缩减保证都要有新的可保存日志。重建历史摘要不代替这些检查。

范围仍是离散事件协议模拟，不是互联网部署或任意跨会话安全。有限 epoch 不复用、FIN 计入容量、单比特损坏/CRC 模型和新会话假设需要与真实代码一致说明。
