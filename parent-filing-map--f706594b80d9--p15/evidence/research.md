# 参考实现与样本核查

查阅日期为 2026-12-03。直接需求证据来自 GLEIF 的申报制度及其实际发布文件。双角色申报、例外独立发布、需区分主体和基金关系均有来源。参考数据管理员需要定期把这些字段合并成交接表是项目对工作流的推断。本项目没有终端用户访谈或真实机构使用量数据。

| 参照 | 实际查看与采用 | 本项目的能力差距 |
|---|---|---|
| [GLEIF Relationship Record CDF 2.1](https://www.gleif.org/en/lei-data/access-and-use-lei-data/level-2-data-relationship-record-rr-cdf-2-1-format) | 对照 StartNode / EndNode 的方向、两种合并关系、三种时间范围、ACTIVE / INACTIVE / NULL、登记状态的含义。采用类型过滤并保留关系、维护、凭证三个维度。 | 只归并会计母公司。基金、分支不进入母公司分母。没有实现所有层级、申报校验或股权网络查询。 |
| [GLEIF Reporting Exceptions 2.1](https://www.gleif.org/en/lei-data/access-and-use-lei-data/level-2-data-reporting-exceptions-2-1-format) | 查看按 LEI 和父角色分类的数据结构；ExceptionReason 可重复，ExceptionReference 也可重复。旧原因码仍可见，NON_PUBLIC 属于 2.1。逐条保留全部原因与引用。 | 自述原因仅按原值展示。不同例外记录中的不同原因组合进入复查；同一条记录的多个原因合法。 |
| [GLEIF Supporting Documents](https://www.gleif.org/en/lei-data/access-and-use-lei-data/supporting-documents) | 页面列出不同用途的 Golden Copy 及 Concatenated 样例。本项目读取 Golden Copy ZIP 的三个 XML 原件；RR 提供一个同时具有基金与合并披露例外的交叉样例。 | 此为格式示例，不能代表全球覆盖率、最新所有权或全量吞吐量。 |
| [GLEIF API](https://www.gleif.org/en/lei-data/gleif-api) | 官方说明确认可搜索父子关系，并对名称和地址作模糊检索；数据基于 Golden Copy。它适合从不完整的实体信息开始发现对象。这里使用已有清单，按 LEI 精确关联并保留可离线交接的输入定位。 | 本地程序没有实体模糊搜索、BIC 映射、自动下载或实时接口。 |
| [GLEIF 数据质量检查](https://www.gleif.org/en/lei-data/gleif-data-quality-management/data-quality-checks/details) | 查阅已有关系的重复与登记状态组合规则。保留原始序号与状态，可以区分来源中的 DUPLICATE 和两条相同事实。 | 没有复刻整个质量规则库。保守分类与时间跨度限制属于本地审计策略。 |

## 样本出处和使用条件

[原始 ZIP](https://www.gleif.org/lei-data/access-and-use-lei-data/supporting-documents/2021-11-23_lei-cdf-3.1-and-rr-cdf-2.1-and-repex-cdf-2.1-xml-samples_v1.1-final.zip) 共 7110 字节，SHA-256 为 `d16cdb555b2476a76d3b36a165394b0e8de1f5bbc5b7a73f5534aca879a243b3`。只解出 XML/ 下的三个数据文件，逐字节散列见 [provenance.json](../examples/official/provenance.json)。GLEIF 将通过 Access Service 提供的 LEI 参考数据按 CC0 1.0 许可发布，并提供格式样例用于验证和测试。[GLEIF 数据使用条款](https://www.gleif.org/en/meta/lei-data-terms-of-use)

RR 为 2021-11-10 05:21:24 UTC，有四条记录。RepEx 为同日 05:21:17 UTC，有十二条例外。LEI 为 11 月 17 日 21:33:51 UTC，十一条。示范清单采用第三份文件里的十一个标识，关系计算只使用前两份同日文件。示例中的 TEST 前缀实体是 GLEIF 格式演示的一部分。另一个目录 boundary 中的实体和事实全部由本项目虚构，用于复现冲突、重复、多个原因、登记失效与时区边界。

## 两期原生样本核查

2026-12-03 再次查阅官方 Supporting Documents 表中 Concatenated XML 的两个下载项，对每个 ZIP 计算 SHA-256，并将包内成员与交付的 RR、RepEx、LEI 文件逐字节比对。首包文件名的 2022-01-17 是样包日期；RR 与 RepEx 文件头分别为 2021-11-18 的 09:26:10 和 09:27:18 UTC。次包的两个文件头为 2022-02-09 的 18:26:10 和 18:26:25 UTC。配套 LEI 文件只用于抽取名录。次包 LEI 文件比该 RR 晚 40 分 33 秒；首包还含有多个相同 LEI 的记录。因此对照入口避免将名称历史引入关系比较。[官方清单](https://www.gleif.org/en/lei-data/access-and-use-lei-data/supporting-documents) · [两包 URL、成员名、散列与名录数量](../examples/releases/provenance.json)

两个 README 演示的输入都是这两份独立格式示例：明确使用原名录或固定并集，才能解释分母。独立 XPath 核对了角色、状态、原因、父标识、集合内序号、去重名录与每期文件 SHA-256。原包 URL 和档案指纹可用于另行从 GLEIF 验证下载。[原始比对结果](v3-release-oracle.json)
