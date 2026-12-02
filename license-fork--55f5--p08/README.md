# LicenseFork

<!-- batch-55f5-release -->
**V3 已验收。** 在 CPython 3.13.2 的 25 包 SBOM 上，只有 CPython 自身的决定改变，另 24 包仍需审查。[已复验源码 59bd4eb](https://github.com/juglanshutao-sudo/codex-random/tree/59bd4ebc934eca49e6b622adf102b91c23f7eb58/license-fork--55f5--p08) · [deskqa 审查](../_lab/batches/20261201-55f5acddbf/reviews/P08-deskqa.md) · [批次交付报告](../_lab/batches/20261201-55f5acddbf/report.md)
<!-- /batch-55f5-release -->

发行工程师可用一份显式策略审核 SPDX 2.2/2.3 包级许可字段。CLI 对每个包返回 allow、review 或 deny，指出 OR 中可选的分支，保留被拒分支的原因，也能给出通向 allow 的可重放选择记录。对应的是使用者录入的政策决定，法律判断由审核者作出。

## 五分钟试跑

需要 Python 3.9 或更新版本。运行时只使用标准库和随附的固定版本标识表。

```sh
python3 licensefork.py expr 'MIT AND (GPL-3.0-only OR Apache-2.0 WITH LLVM-exception)' --policy examples/policy.json --explain
python3 licensefork.py sbom examples/Python-3.13.2.tgz.spdx.json.gz --policy examples/policy.json
python3 licensefork.py sbom examples/Python-3.13.2.tgz.spdx.json.gz --field licenseDeclared --policy examples/policy.json --json
```

第一条命令选择 MIT 和 Apache-2.0 WITH LLVM-exception。JSON 的 witness 记录两段原字符串的字符范围及策略条目位置，例如第二个叶子的范围为 `[25,55)`，策略条目为 `/allow/3`。第二条命令审核完整的 Python 3.13.2 源码包 SBOM，得到 1 个 allow、24 个 review。第三条得到 25 个 review，原因是该文件所有包都缺少 licenseDeclared。字段选择由调用者决定，默认读 licenseConcluded。退出码 0 表示全部允许，1 表示存在拒绝或待审，2 表示输入或策略错误。包级错误也会显示在报告中，其余包继续审核。

## 评估一次策略修订

发布负责人可以把同一 SBOM 的同一个字段送入两份本地策略，复核修改规则影响到的包：

```sh
python3 licensefork.py compare examples/Python-3.13.2.tgz.spdx.json.gz --policy examples/policy.json --candidate-policy examples/proposed-policy.json
```

演示的草案将 PSF-2.0 从 allow 调整为 review。在真实发布物中，只有第 6 项 CPython 发生变化，原因分别指向原版 /allow/2 与草案 /review/2。其余 24 个包仍需人工审查。两份策略都是演示数据。加上 `--json` 可导出两份策略的散列、源文档指纹、所有改变的叶子和 OR 选择、前后完整见证以及输入错误。即使两个版本都允许某个包，也可能改变选中的许可或备选分支，两种变化都会进入报告。仅调整规则排列顺序会保留决策结果。退出码按草案结果计算。比较固定一个发布物，审查两份不同 SBOM 的版本差异属于另一项工作。[可重跑的发布物比较回执](evidence/release-policy-comparison.json)

## 输入、规则和证据

策略 JSON 支持 allow、deny、review 三个数组，任何数组都可省略。每个条目只能是一项已知许可证、已知的精确 WITH 组合，或用户定义的 LicenseRef。重复、冲突、拼错的官方标识或把 OR 写进策略条目均会使加载失败。示例策略仅代表一套演示选择。

- 采用 SPDX 许可证表 3.26.0 的 680 个许可证标识和 77 个例外标识。官方标识在查表时忽略大小写，运算符大写。LicenseRef 标识保留大小写；批量审核依据命名空间和提取文字的 SHA-256 精确定位定义。
- 优先级从高到低为紧贴标识的 `+`、`WITH`、`AND`、`OR`，括号可分组。含 `+` 的标识与其基础项分别匹配。完整 WITH 组合独立匹配。普通许可上的 allow 或 deny 都不会自动延伸至包含例外的组合。
- 以 deny < review < allow 排序。AND 取所有子项中的最低等级，OR 取最高等级。OR 保存所有可选直接子项的零基索引，并在多项可选时记录源顺序最前的一项。将此规则递归应用于已选择的分支可得到一个具体方案；整棵树同时保留其余选择。无需枚举 AND 之内多个 OR 的笛卡尔积。
- 未知标识、无规则的已知标识、显式 review、独立的 NONE 或 NOASSERTION 都有可区分的理由。非法语法单独报 error。字符坐标从零开始、右端开区间，EOF 的空范围定位缺少的操作数。批量 JSON 报告保存包的 SPDXID、名称和字段 JSON Pointer。
- 最多读取每条表达式 65536 个字符、8192 个 token、48 层括号。SBOM JSON 一次性读入内存。只审核包表选定字段，未解析外部文档、许可内容或依赖关系；空包表返回空计数和退出码 0。

## 跨文档复核

包名必须是非空字符串；SPDXID 必须符合 SPDXRef 语法且在包、文件、片段和文档标识中唯一。有歧义的包标记为 error，其他包仍会审核。JSON 的 provenance 保存文档元信息、选定字段和原输入字节的 SHA-256（gzip 取解压后的完整字节）。同时保存原策略字节散列及规范化策略散列；后者对按原子、命名空间、文字散列排序的四元组 [atom, namespace, text hash, status] 使用紧凑、ASCII 转义的 JSON 数组编码，然后计算 SHA-256。重排数组或改变官方标识大小写会保留规范化散列，原始文件散列及 rule 指针仍能区分具体版本。

带有 LicenseRef 的 allow 或 deny 需在对应数组内使用对象。例如，先用未绑定策略运行并查看叶子的 binding，从该指针复核原始 extractedText 后，再显式录入决定：

```json
{"allow":[{"atom":"LicenseRef-Internal","documentNamespace":"urn:example:release-7","extractedTextSha256":"2d711642b726b04401627ca9fbac32f5c8530fb1903cc4db02258717921a4881"}]}
```

上例散列对应单字符 x 的 UTF-8 字节。提取文字中的换行和空格都计入散列。换命名空间、换文字、缺少或重复定义、只有未绑定的历史 allow/deny 字符串、独立表达式没有文档、外部 DocumentRef 均留下 review 原因。对于含未知项的 OR，已知允许分支仍可独立提供凭证。未绑定的字符串 review 可标记显式人工复核。

## 使用场景与参考差距

以下为公开资料核对，日期为 2026-12-01。此次演示改善的是可复核的输出，未测量团队节省的工时。

1. Python Release Managers 在 2025-02-04 发布的 3.13.2 源码包 SPDX 文件中记录了 25 个包，其中 24 个 licenseConcluded 是 NOASSERTION。推论：接收此发布物的工程师需要区分“发布者未给结论”和“触犯本地规则”。本例能逐包定位这 24 项并指出唯一的匹配规则。Python 同时发布制品校验材料，LicenseFork 只消费用户提供的本地 SBOM。[正式发布页](https://www.python.org/downloads/release/python-3132/) · [原始 SBOM](https://www.python.org/ftp/python/3.13.2/Python-3.13.2.tgz.spdx.json)
2. GitHub dependency-review-action 在 PR 中按允许的许可证检查新依赖。其 2025-06-06 的公开议题描述了维护 deny 清单容易漏掉新标识，以及人工复核后如何处理许可数据不完整的包。这里将未列出项保留为 review，原子上出现明确的本地拒绝才进入 deny。GitHub 的产品会比较 PR 依赖变化并处理按包豁免，本工具审核一份给定的快照。[动作配置](https://github.com/actions/dependency-review-action/tree/v4#configuration-options) · [维护者议题 #938](https://github.com/actions/dependency-review-action/issues/938)
3. cargo-deny 在 crate 图上检查 allow 清单，把 Apache-2.0 WITH LLVM-exception 与普通 Apache-2.0 区分，并支持限定 crate 的例外。这直接约束了本工具的精确组合匹配设计。cargo-deny 支持图收集和逐 crate 例外，本工具用输入的 SPDX 包表和同一组规则。[cargo-deny 配置与示例](https://embarkstudios.github.io/cargo-deny/checks/licenses/cfg.html)
4. SPDX Annex D 的 LGPL-2.1-only OR BSD-3-Clause AND MIT 示例明确 AND 优先，并定义 WITH 的左操作数与例外匹配方式。该规范也覆盖 RDF 等表示形式；本实现只解析字符串，并输出本地政策证据。[SPDX 2.3.1 Annex D](https://spdx.github.io/spdx-spec/v2.3.1/SPDX-license-expressions/)

## 复核与归属

P08 / LicenseFork。实现由本项目负责人编写。程序和测试采用 MIT，详见 LICENSE。事实性标识表由官方 license-list-data v3.26.0 两个 JSON 文件的短标识字段提取，保留已弃用标识，没有复制许可证正文。真实 Python 发布 SBOM 的 dataLicense 为 CC0-1.0；示例只将完整原始字节用 gzip 重新储存。下载地址、原始哈希和重跑结果见阶段记录。[SPDX 许可证数据](https://github.com/spdx/license-list-data/tree/v3.26.0/json) · [生成数据的来源说明](https://github.com/spdx/license-list-data/tree/v3.26.0#license)

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v
python3 evidence/v0_probe.py
```

[阶段记录](evidence/stages.md) · [测试](test_licensefork.py) · [示例策略](examples/policy.json)
