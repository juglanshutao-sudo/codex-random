# 证据与对照

资料核对日为 2026-12-01。发布者发现摘要差异后需要解释差异来源是本项目的推断。以下工作流直接表明发布工程师确实需要控制这些字段，未直接观察其使用本工具。

| 已查看的资料/方式 | 观察到的能力或操作 | 项目承诺及差距 |
|---|---|---|
| [Apache Arrow 发布脚本](https://apache.googlesource.com/arrow/+/05e64889fac700eda737e6fb7410382f0ae7219d/dev/release/utils-create-release-tarball.sh)，读取 25–29、90–122 行；[该源码快照日期](https://apache.googlesource.com/arrow/+/05e64889fac700eda737e6fb7410382f0ae7219d) 为 2025-09-12（提交者时区），该提交用于定位快照 | 发布候选使用 GNU tar 固定组、UID、模式与排序，按环境变量控制时间，再用 gzip 省略原文件名和时间。 | 从已有两份工件找出字段差异；不用修改发布管线。示例用 GNU tar 把本项目源文件打包两次，再回查真实输出。V3 可通过相同 tar 摘要与不同 gzip 首头时间直接定位压缩步骤。 |
| [Reproducible Builds 的 Archive metadata](https://reproducible-builds.org/docs/archives/)，阅读修改时间、顺序、用户/组、PAX、权限各节 | 给出字段为什么受构建环境影响，以及可操作的归档选项。 | 将原因细分到路径和值，PAX 时间保留完整小数。文档讲述预防与修复，本工具聚焦诊断。 |
| [diffoscope](https://diffoscope.org/)，阅读机制、输出示例索引及 Features，并未安装运行 | 可递归展开多种工件、转换二进制格式并比较，还能模糊匹配改名。 | 轻量工具对 tar 比较产出可直接消费的字段、重复成员配对见证；缺少跨格式深度分析和近似改名检测。 |
| [Python tarfile](https://docs.python.org/3.12/library/tarfile.html)，阅读格式、TarFile.getmember / getmembers / extractfile 的语义；本机实测 CPython 3.12.14 | 同名成员按名称查找指向最后一个，但逐成员迭代能读取每次出现的不同内容，同时解析 PAX 与链接。 | 使用真实 TarInfo 对象和增量哈希；建立重复成员匹配与最短移动证据。本工具额外要求完整结束标记。V3 采用流式读取，在同次扫描内完成外层与解码后 tar 的哈希。 |

关键难点是保留同名条目身份、把纯插入和相对移动分开，以及从解析后的语义中识别未知的容器级差异。验收通过两侧字段、实际发布示例、损坏输入、PAX 小数秒、重复项，以及小规模全排列序列的穷举裁判进行。
