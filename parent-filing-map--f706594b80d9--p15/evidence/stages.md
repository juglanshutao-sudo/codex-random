# 验证记录

## V0：验证两种来源能按角色归并

先解开 Golden Copy 原包，检查 SHA-256 和每份文件头。以 lxml XPath 分别查询直接和最终会计合并记录、对应例外原因；对已列举的十一家机构输出二十二条预期结果。风险是误把基金关系算作母公司或把缺报当作“无母公司”。

运行 `python3 tests/official_oracle.py`。独立于生产解析器的结果为 2 条母公司、12 条例外、8 条缺记录。基金主从与管理人两行均未进入母公司栏。V0 的[原始结果](v0-xpath.json)保留了每一个标识和预期值。V0 遗留问题包括关系过期与登记过期、重叠候选、同一原因的重复记录及跨快照混入。

## V1：离线申报交接表

实现单次顺序扫描的 Python CLI，输出 CSV、结构化 JSON、同批次姓名补充、时间边界和歧义分类。增加原生 XML 证据序号、全部例外原因和引用、多条相同事实的去重汇总、各文件摘要与时间戳。针对 V0 风险添加独立的合成数据及正常入口回归。合成数据的四个角色分别得到 CONFLICT、LAPSED、EXCEPTION、NOT_CURRENT。冲突角色能追溯三个关系记录及一条例外。

```bash
python3 filing_map.py --rr examples/official/GoldenCopy_rr.xml --exceptions examples/official/GoldenCopy_repex.xml --watchlist examples/watchlist.txt --as-of 2021-11-10 --format json
python3 tests/test_filing_map.py
python3 tests/official_oracle.py demo/official-map.json
```

十二项 CLI 回归实际通过；独立 XPath 与交付表逐一比较了 22 行，复核的三个原始成员指纹均匹配。完整输出见 [CLI 测试](v1-tests.txt) 及 [XPath 复验](v1-xpath.json)。示例只验证小型数据语义；没有全世界 LEI 全量基准或独立用户使用研究。未验证完整 XSD，未推断输入日期之外的关系。独立评审状态由批次协调者维护。

## V2：复现并修复独立评审反例

直接修改官方 RR 的目标记录，分别复现 PFM-1 自指和 PFM-2 晚于快照 100 纳秒。修改前两者都得到 REPORTED，计入覆盖的均为 14 个角色。自指修订保留原始 EndNode、child、RR 条目位置及 SELF_PARENT，当前行进入 AMBIGUOUS，另一角色照常计算。时间修订使用 UTC 整秒和纳秒整数比较，只有确实细于 1 纳秒的非零小数才按能力边界拒绝，错误列明输入和条目。快照间隔阈值也使用整数比较。

运行 `python3 -B tests/test_filing_map.py`，14 项通过。自指两个角色、精确边界、晚 100 纳秒开始、早 1 纳秒结束、等价时区及更细输入的实际退出码、条目和覆盖数见 [V2 反例结果](v2-counterexamples.json) 与 [测试输出](v2-tests.txt)。原始 V1 文件的可复现表保持一致。开放的 V1 评审见 [product.md](../reviews/product.md)。

## V3：跨原生发布的逐角色证据对照

增加双发布 CLI，逐份复用单期解析器，按相同 LEI 与角色对齐。保留两侧记录、源序号与全量文件散列。支持固定清单、分期清单、发布范围变化及时间导致的状态变化。清单变动、缺证据、已申报母公司变化、例外变化均给出不同观察结果。以固定清单进行的两次读取共用一次解析出的清单及指纹。

从 GLEIF 两份 Concatenated 官方样例原包逐字节核对六个 XML，再用独立 XPath 重建两个名录及每一角色的两侧状态、母公司、原因与位置。保留每个[原始成员的散列与来源](../examples/releases/provenance.json)。执行 README 的正常入口得到两套 CSV、JSON。首期 14 行 Level 1 记录中有 11 个唯一 LEI，次期 18 个，交集为零。固定并集 29 个机构，在 58 个角色中观察到后期缺证据 14 行、新见证据 36 行、两期均缺 8 行。按各期名录比较，共同分母为零，只有 22 条退出观察和 36 条新进观察。独立验证复现 [两组各 58 行](v3-release-oracle.json)。

```bash
python3 -B tests/test_filing_map.py
python3 -B tests/test_comparison.py
python3 -B tests/release_oracle.py
python3 -B tests/official_oracle.py demo/official-map.json
```

9 项新增的双期 CLI 回归通过，覆盖分母、时序、部分名录重叠、范围差异、记录重排、同义时间、换母、例外转换、续办提示、有效期边界及复查优先级。[V3 CLI 实测](v3-tests.txt) · [合成审计案例输出](../demo/changes-audit-case.json)。两份官方包是不同构成的教学/格式样本，真实企业的两期经营情况没有在此得到验证。V3 交付等待独立复验。

## V4：混合待查与缺证据的审计队列

[V3 独立复验](../reviews/final-product.md) 的 PFM-3 复现了四种漏项。作者用相同子 LEI、会计直接角色和原生合成 XML 重现首例。前期删除首条 RR，后期保留原记录并追加另一母公司的有效关系，调整两期的 RecordCount。修改前 CLI 将 MISSING→CONFLICT 归入 EVIDENCE_FIRST_OBSERVED，REVIEW_REQUIRED 汇总为零。两条候选均为可定位的真实输入行。其余三个方向和状态组合见原独立报告。

V4 的比较 JSON schema_version 为 2。每条并集行导出 review_required、review_sides 和 missing_sides，按照每一侧的原始状态计算；统计只对同一角色计一次。可比角色如有冲突或待查，主要观察码为 REVIEW_REQUIRED。清单变化或发布范围变化时保留这些主要观察码，并同时标出已有一侧的待查事实。全体复查与可比复查的数量分别列明，两期的冲突和歧义另按状态计数。原始证据序号、候选标识、覆盖分母均可单独核对。

执行 `python3 -B tests/test_review_visibility.py`，15 项正常 CLI 案例分别重读 CSV 和 JSON。四个双向混合反例都进入复查汇总且保留缺证侧。原 PFM-3 的后期证据仍为 RR 第 1、3 条。两侧均需审核时，一个角色在总体只计一次。对照组包含正常初见/缺失、进入/退出清单、发布方变化和范围变化叠加名录变化。证据及逐侧汇总见 [15 项结果](v4-review-visibility.json)。双期成品已按新结构再生成。历史 V1–V3 验证结果和独立报告保留，等待 V4 独立复验。
