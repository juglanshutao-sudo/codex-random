# Share Ballot · 公共预算的等份账

给集体决策课程的演示者与结果复核者。把项目成本和匿名批准票交给程序，可以看见每一轮是谁付了多少、平手怎样打破，以及明明还有钱，哪些项目仍买不起。

## 现场演示

在本目录运行 Python 3.10+，全部使用标准库。此处提供的两个虚构街区选举和账本均可离线使用。

```sh
python share.py run examples/quayside.json > my-ledger.json
python share.py verify examples/quayside.json my-ledger.json
python share.py replay examples/quayside.json my-ledger.json
python share.py replay examples/tie.json examples/tie.ledger.json
python tests/probe.py
```

**手算码头街区。** 预算 12，每人起始余额 3。三票支持的坡道花费 8，每票付 8/3。长椅花费 3，两位支持者余下 1/3 与 3，第一位付清 1/3，另一位补 8/3。此时总余款 1，遮阳项目的两位支持者只能凑齐 2/3，离成本 2 尚差 4/3。另一个样例两个项目均有两张有效票，按 ID 顺序选 paths，两票各付 1，预算耗尽。

## 从公开格式复算

三条命令均按文件扩展名读取 Pabulib 的 UTF-8 `.pb` 批准票，读取 META、PROJECTS、VOTES 三段；列名决定位置，支持引用字段、分号、换行和 BOM。项目和选票 ID 沿用下文的 ASCII 规则。防止数据遗漏的检查包括声明数量、重复 ID、未知项目及行宽。每行 VOTES 代表一张独立等权批准票，空白票也拥有份额。对有类别预算、区域配额、排斥关系或其他附加规则的实例，计算解释为单总预算下的重算，额外字段不参与选择。

```sh
python share.py verify examples/quayside.pb examples/quayside.ledger.json
python -m unittest discover -s tests -v
python tests/public_instance.py
```

前两条完全离线。最后一条联网从固定提交读取真实的 2022 年图卢兹第 11 区实例，核对原始文件 SHA-256，在内存中计算、逐项验账，仅输出汇总。262 张批准票、10 项、总预算 €400,000，在本文规则下顺序选 203、119、127，余 €336,000。该文件记录的市政规则是 greedy，因此这个结果是按基本等份法计算的情景。没有随仓库分发该市政数据或逐票账本。[Pabulib 固定版本](https://github.com/pabulib/pabulib_files/blob/433d5522e8c20f554695f7b18e8567405fcac4b5/pb_files/France_Toulouse_2022_11_-_Bonhoure_Guilhemery_Chateau_de_lHers_Limayrac_Cote_Pavee.pb) · [真实运行结果](evidence/v3-public.txt)

## 规则和输入

JSON 对象含 budget、projects、ballots。项目 ID 映射到正成本，选票 ID 映射到批准项目 ID 数组。空白票保留其等份，至少一张票。ID 用 ASCII 字母、数字、连字符和下划线，最多 128 字符。非负金额可以写作 JSON 整数，或字符串形式的十进制与分数，如 `"0.10"`、`"1/3"`。成本严格为正。重复键、重复批准、未知项目及 JSON 浮点金额均会返回错误。

这里采用批准票、成本效用的基本等份法。对每个剩余项目，寻找最小共同支付上限 q，使所有支持者的 min(余额, q) 合计为成本 c；支持者全体余额不足时排除。将已无力承担均摊额的人依余额从低到高扣至零，其他人均分剩余成本。选择 c/q 最高的项目；精确相等按项目 ID 的 ASCII 字典序取首个（例如 10 排在 2 前）。该政策会影响结果。每笔金额使用任意精度有理数。每轮重算全部剩余项目。

没有补足步骤，余款归属于原票。终止标签按顺序判定为预算耗尽（含初始预算为零）、全部项目已获资助、剩余项目各自的支持者资金不足。未选项目的 shortfall 是其成本减去支持者当时的可用余额总和。

## 账本如何查验

原选举与证书分别保存。证书绑定规范化输入的 SHA-256，列出所有候选的 cap（不可负担写 null）、有效票数、完整首位平手集合、胜者的逐支持票支付和全部票的轮末余额。非支持票的当轮扣款恒为零。摘要保存最终余款以及各未选项目的缺口。复核成功输出 OK，失败返回非零。指纹用于匹配输入；选民身份、票源真实性需要由外部流程确认。

独立检查程序 verify.py 只共享输入解析，逐条检查证书。它用支付方程检验 q，并要求 q 位于 (0, 最大支持者余额]。区间内总支付严格递增，故恰好收齐成本的解唯一；大于最大余额的伪造阈值即使也满足总额仍会被拒绝。它同时核对所有项目的分数、首位平手、逐人扣款、预算守恒及终局无可负担项目。

## 需求、参照和来源

- 方法官网用有效票数和共同分摊解释居民预算。教学者需要逐笔演算低余额者的最后一次扣款，本例保留可逆推的精确分数。[规则讲解](https://equalshares.net/explanation/)
- Pabulib 的公开样例分开列出项目、成本和个人批准表。其资料库还明确记录某些选举仅含线上票等限制。输入与原始证书应当配对核查，公众复算结果取决于覆盖范围。[公开数据格式和样例](https://pabulib.org/format) · [资料库](https://pabulib.org/)
- Pabutools 的示范调用显式指定 Cost_Sat，并演示预算增量补足。课程需要分辨基本规则留下的资金与后处理分配。本项目固定成本效用并保留终局缺口。[计算与 Pabutools 示例](https://equalshares.net/implementation/computation/) · [论文与实证背景](https://www.ijcai.org/proceedings/2023/297)

源码、测试及随附选票为本项目原创，未打包外部投票资料、库代码或市政选民信息。参照仅作为方法与格式资料。实现用 Python 的 fractions、json 与 hashlib，CLI 已在 Linux/Python 3.12 实跑。输出账本含逐票明细，适用于可公开的匿名或虚构选票。

[独立审查](reviews/p15.md) · [开发与验证记录](ITERATIONS.md) · [实际演示输出](evidence/v2-replay.txt) · [完整账本](examples/quayside.ledger.json)
