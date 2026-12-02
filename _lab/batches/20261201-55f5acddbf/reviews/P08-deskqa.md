# P08 · LicenseFork · 独立交付审查

任务 20261201-55f5acddbf-P08。审查者 deskqa 独立于作者。从提交 `28011bc571018af2eca48047ea3544555677c2b5` 提取 P08 树 `f540eb7e5e813e46ed23a386de544b2f99d11d2e`。Linux、CPython 3.12.14，未改动原项目。结论为常规策略计算可复现，含身份残缺或跨文档自定义许可的放行凭证需要修订。

## 拿到 SBOM 后能复核什么

执行 `python -B -m unittest -v` 得 11/11。对 examples 中完整的 Python 3.13.2 发布文件运行 `python licensefork.py sbom INPUT --policy examples/policy.json --field FIELD --json > report.json`。分别重开两个字段的 JSON。licenseConcluded 得 allow=1、review=24，退出 1。唯一允许的软件包 CPython 使用 PSF-2.0，字符范围 [0,7)，对应演示策略 /allow/2。licenseDeclared 得 review=25，退出 1。独立解压原件可见 SPDX-2.3、dataLicense CC0-1.0、25 项 packages、正式发布 URL 的 documentNamespace。解压前后处理中的原 JSON 字节 SHA-256 为 `2ad0a9f240f8c94f3bb44d9053d3b04f1b6644d27a39bf37d8517d9ff47853bc`，匹配项目登记的来源散列。[Python 正式发布物](https://www.python.org/ftp/python/3.13.2/Python-3.13.2.tgz.spdx.json)

单表达式 `MIT AND (GPL-3.0-only OR Apache-2.0 WITH LLVM-exception)` 退出 0，witness 精确回指 [0,3)、[25,55) 和策略 /allow/0、/allow/3。官方规范允许 AND、OR 两侧使用括号作分隔，工具也接受 `(MIT)OR(GPL-3.0-only)`。[SPDX Annex D](https://spdx.github.io/spdx-spec/v2.3.1/SPDX-license-expressions/)

我从三个原子 GPL-3.0-only、Apache-2.0、MIT 取 27 个有序三元组，在一份包表中分别写成 (X OR Y) AND Z，以独立的 min(max(x,y),z) 比较，27/27 命中。每个放行 witness 的字符区间都切回原叶子。三行混合报告依次使用 MIT、`MIT AND`、NONE，返回 2，仍输出 allow/error/review 三行与各自字段指针，中间错误定位到 [7,7)。损坏为非 JSON 的有效 gzip 返回 2，并给出 JSON 行列信息。

## 缺少包标识也能全绿

**高，P08 批量输入负责人。** 从真实文档保留一个包，将 licenseConcluded 改成 MIT，删除该包的 name 和 SPDXID。使用上述命令和演示策略后退出 **0**，counts 为 allow=1，输出 row 的 package 和 spdx_id 都是 null，witness 为 /allow/0。字段指针 /packages/0/licenseConcluded 只对原字节有意义，无法标识接收方应该放行什么包。batch 在第 211 行直接 get 两个标识。建议对缺失/类型不符的 name 和格式不符或重复的 SPDXID 产生逐包诊断，保留同文档其他行。SPDX 2.3.1 第 7.1、7.2 节分别要求单一名称和唯一 SPDXRef 标识。不要求为此实现全规范验证器。[SPDX 包信息](https://spdx.github.io/spdx-spec/v2.3.1/package-information/)

## 跨文档的同名 LicenseRef 产生同一凭证

**高，P08 策略及报告负责人。** 取同一 CPython 包生成两份文档，分别使用 `https://example.org/spdx/test-one` 与 `https://example.org/spdx/test-two` 两个 documentNamespace，package.licenseConcluded 都为 LicenseRef-Internal。两份 hasExtractedLicensingInfos 中该 ID 的 extractedText 分别写为 “Redistribution is permitted.” 和 “Redistribution is prohibited.”。同一策略为 `{"allow":["LicenseRef-Internal"]}`。两次执行均 exit 0、allow=1，并生成**字节相同**的报告，SHA-256 均为 `853900c5c407ce1df49b26e2caa0b046230d5de47304952fe74e46394d8d5c4e`。工具没有判断这两段文字，风险来自无命名空间限定的规则命中。README 披露由调用者控制规则使用范围，但独立收到此凭证的发行人员连原文档身份都无法检验。建议在 SBOM 包报告中保留文档身份、策略和输入散列，并提供对自定义允许项按文档约束的规则；不熟悉的文档保持 review。外部 DocumentRef 的解析以及实际法律判断未在本审查范围。[SPDX 自定义许可信息](https://spdx.github.io/spdx-spec/v2.3.1/other-licensing-information-detected/)

## V3 独立复验及判定

从提交 `59bd4ebc934eca49e6b622adf102b91c23f7eb58` 解出项目树 `c802a981234e70354adb95ea2b6bdb0fdb4853cb`。CPython 3.12.14，19/19 项测试通过。对 V1 原本的 missing-identity.spdx.json 运行 sbom，退出 2、error=1，消息同时指明名称与 SPDXID 缺失。V1 两份不同命名空间的文档配原未绑定 allow 策略均退出 1、review=1；回执分别保留 test-one/test-two 及不同的输入散列 d5bde032…/347d39aa…。再按第一份文档的 namespace 及许可文字 UTF-8 的独立 SHA-256 绑定规则，第一份退出 0、allow=1，第二份退出 1、review=1。保留第一份的命名空间与策略，只给提取文字末尾加一个空格，亦转为 review。**原有两项放行缺陷均已关闭。**

执行 `python licensefork.py compare examples/Python-3.13.2.tgz.spdx.json.gz --policy examples/policy.json --candidate-policy examples/proposed-policy.json --json` 并重开输出，25 包中 1 变、24 不变。变化行 /packages/5/licenseConcluded 为 CPython，PSF-2.0 从 /allow/2 的 allow 改为 /review/2 的 review，候选 25 个均为 review，程序退出 1。回执绑定原输入散列 2ad0a9f2…、基线策略原字节散列 9812d9a3…、候选策略原字节散列 f7355c1a…。此树的包身份、文档绑定及同一 SBOM 的双策略对照通过。报告表达的是给定规则的结果，具体权利及外部文档仍需人工审核。
