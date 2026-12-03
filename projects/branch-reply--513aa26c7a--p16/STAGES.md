# 实现记录

## V0 · 迹相同是否仍需两个防守分支

目标为复核最小模型的迹集合与防守选择。实际编写两份无环合成输入和只面向此例的原型。运行 `python3 -B evidence/v0/probe.py > evidence/v0/raw.json`，退出 0。输出列出四条迹、一次攻击、两个合法应答及各自缺失的动作。阶段范围限于特定的无环样例。输入、脚本和原始输出摘要见 [V0 校验单](evidence/v0/sha256)。

## V1 · 通用求解、证书与读回

目标为兑现完整的有限图比较。增加通用 JSON 解析、同步不动点求解、正反两型证书、签名分割复验、逐层选择 CLI、两套重开示例和可复现实验。源码按输入、求解、校验、使用入口分开。运行环境为 Python 3.12.14。

| 命令 | 实际结果 | 原始证据 |
| --- | --- | --- |
| `python3 -B -m unittest -v` | 8 组回归通过，其中 256 对小图以关系枚举校验 | [测试输出](evidence/v1-tests.txt) |
| `python3 -B test_branch_reply.py --samples` | 120 对图，44 对成立、76 对失败，签名分割与求解器分歧 0 | [逐例输入与结果](evidence/v1-random.jsonl) |
| `branch_reply.py compare / check / walk`（完整参数见输出） | 双例导出与读回，两个失败分支都走到无应答；非法第三选项退出 2 | [CLI 记录](evidence/v1-cli.txt) |

V1 冻结内容绑定 [SHA-256 清单](evidence/v1-sha256.txt)。尚待独立审查反馈，尚无 V2 修正或 V3 深化结论。当前范围及规模限制见 README。
