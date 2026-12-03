# P16 · 独立终审

**声明范围内通过。** 旧模型、部分修订、完整修订能分别生成可核验证书；从失败策略导出的可移植模态公式，其真假和适用边界经单独解释器逐状态复查。

批次 20261202-513aa26c7a，项目 P16，评审 /root/systemqa，冻结提交 `7c5a5ccc927dca571029e424c8762ef8f95d97b6`。2026-12-03 UTC，Linux 6.18.64 x86_64、Python 3.12.14。核对了作者修订、当前目录对冻结版本的差异及 V3 清单。

## 协议修订与旧反例

在项目根运行 `python3 -B reviews/independent-probe.py` 与 `python3 -B reviews/independent-final-probe.py`。旧的三路、第 7 轮失败证书仍可沿三条应答走到无匹配处。42 对三状态图与候选关系完全穷举的结果仍是 32 负、10 正。[旧探针结果](independent-final-original.txt)

真实运行 compare/check/walk，分别验证发送后可取消或重试的协议。旧实现的两种防守均能走到失败端点。另以可达子集对检查所有有限迹，旧、部分、完整模型各只需访问 4 对子集，均与规格同迹。对完整公式的旧/部分/完整结论依次为假、真、真。检查“可取消且可重试”子式，满足状态由空集变为仅 timer-armed，再变为 timer-armed 和 cancel-armed。重新计算强互模拟判断依次为假、假、真。[协议与模态输出](independent-final-new.txt)

## 独立构造的模态反例

另造两个系统，左图的 begin 有 3 个后继，分别缺 commit、cancel、retry 的一个动作。右图包含与左边相同的 3 个后继，还多一个三个动作都可做的后继。只有右侧的额外应答可直接攻击成功。求解结果列出全部三个合法防守；生成 6 节点的公式 `[begin]([commit]⊥ ∨ [cancel]⊥ ∨ [retry]⊥)`，即每个 begin 后继至少缺一个动作。[可重放的公式反例](independent-final-hml.json)

独立递归解释器直接从原始边列表求真值，核对公式每个节点在两图每个状态的结果，共 66 项，无差异。左初态真、右初态假。无 begin 出边的终态满足全称公式，符合空后继的规则。向左图初态另加无关的 audit 边，旧性质仍真，而新一轮强互模拟失败，清楚给出一条性质与整图等价性的边界。把公式根改为引用自身时 holds 以 2 退出。[独立探针及数据生成方法](independent-final-probe.py)

`python3 -B -m unittest -v` 15 组均通过，`sha256sum -c evidence/v3/sha256.txt` 全部通过。[回归输出](independent-final-regression.txt) · [冻结清单复核](independent-final-integrity.txt)

**适用范围**　有限、离散、非概率 LTS 的强互模拟及该工具的模态公式格式。本次未执行 mCRL2/CADP 的二进制对比，也未接入真实网络或计时协议。公式能复查给定诊断，不保证最短，也不能单独证明模型等价。

