# 依据、参照和来源

实际访问日期均为 2026-12-02。以下“范围”描述核读的仓库文档展示的工作流。三个工具没有安装在本机，此处未报告运行它们的性能或兼容性。

| 来源 | 文档中的实际能力 | 与本项目的接口 |
|---|---|---|
| [pycldf](https://github.com/cldf/pycldf#validation)，Apache-2.0 | README 给出单个数据集的 validate、重复主键错误与 stats 的按表计数 | 本工具照顾键完整性，额外比较两个发布的外部格成员集合，仍可并行使用上游全量验证 |
| [pyconcepticon](https://github.com/concepticon/pyconcepticon#usage)，Apache-2.0 | 示例从本地版本的概念目录读出清单、概念标识和 gloss，并提供 lookup CLI | 在目录端核实候选的含义；本工具保留 Wordlist 中记录的映射和受影响词形 |
| [pylexibank](https://github.com/lexibank/pylexibank#the-cmd_makecldf-method)，Apache-2.0 | cmd_makecldf 整合 Glottolog、Concepticon、CLTS，配置词形并生成数据集 | 整理者可用它生成两个快照，再审查外部单元的成员变化 |
| [CLDF Wordlist](https://github.com/cldf/cldf/tree/master/modules/Wordlist) | 模块和组件为各表及属性赋予稳定 URI | 工具按元数据语义和声明的外键联结；测试包含改列名和非主键外键 |
| [Blum 等，2025-06-23](https://ore.eu/article/view/924) | Lexibank 2 报告标准化不足妨碍重用，并说明如何依据语言和概念的标准化引用预计算语义特征 | 公开需求证据是作者报告的标准化和重用难题。推导出的使用场景是发布前审核格子归属；没有访谈或采用数据 |

## 使用的真实输入

原始调查为 Bryan Allen (2007), *Bai Dialect Survey*, Dallas: SIL International。CLDF 数字化资料由 lexibank/allenbai 提供。上游文件下载自下列固定提交的 cldf 目录。

- [较早提交 17c0e3d](https://github.com/lexibank/allenbai/tree/17c0e3d64995713a702d65041663fa498f806a89/cldf) 与[该版 LICENSE](https://github.com/lexibank/allenbai/blob/17c0e3d64995713a702d65041663fa498f806a89/LICENSE)。
- [较晚提交 7fa0233](https://github.com/lexibank/allenbai/tree/7fa023362c5d561b134ecfdb1ca90d2ad91024a2/cldf) 与[该版 LICENSE](https://github.com/lexibank/allenbai/blob/7fa023362c5d561b134ecfdb1ca90d2ad91024a2/LICENSE)。

两版 LICENSE 的标题均为 Attribution-NonCommercial 4.0 International，元数据和 README 写作 CCBY-NC。演示词形、表结构和值由本项目编写。真实摘录由程序从历史输入计算而成，保留输入列出的书名、目录版本和许可。算法独立实现，未复制上述软件源码。[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)
