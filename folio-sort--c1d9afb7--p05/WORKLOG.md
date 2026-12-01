# P05 · Folio Sort

批次 20261201-c1d9afb7，槽位 P05，注册 40653bc，负责人 /root/p05。用途为实用软件，需求来源为已公开的馆员操作流程。历史及同期避重由主批次登记协调。原候选 BagIt 验证与先前登记冲突，注册前替换，未计作独立项目。原有限试验在 bagit-python 1.9.0 中复现了标准 %25 转义与接收方的兼容差异，未开始仓库实现。

## 来源与取舍（2026-12-01 查阅）

| 参照及实际查看方式 | 依据、采纳与范围 |
| --- | --- |
| [Koha 22.11 馆员手册](https://koha-community.org/manual/22.11/en/html/cataloging.html#managing-staged-records) · 阅读暂存记录管理说明 | 馆员在入库前看匹配摘要、差异和多个候选，再选择忽略或替换。可观察目标是离线报告可以指回每条命中的来源和值。未运行 Koha，未测试 ILS 集成。 |
| [Library of Congress 001](https://www.loc.gov/marc/bibliographic/bd001.html) 与 [020](https://www.loc.gov/marc/bibliographic/bd020.html) · 阅读字段定义，运行其 MARCXML 实例 | 003 界定 001 的机构；020 可重复并含套书/分卷号码和取消号码。目标是同机构核对、保留限定和取消项，避免按整部作品盲目归并。 |
| [pymarc Record.isbn](https://pymarc.readthedocs.io/en/latest/_modules/pymarc/record.html) · 阅读便利属性源码，运行 5.3.1 解析两个真实文件 | 便利属性提取首个 ISBN。本工具按原字段顺序审计全部 020$a 和 020$z，并把号码与题名及原始位置联系起来。 |
| [International ISBN Agency](https://www.isbn-international.org/index.php/node/10) · 阅读号码结构，另用 python-stdnum 2.1 作独立算例 | 观察到的 ISBN 相等只构成出版物线索；离线校验的能力不延伸至分配真实性。 |

**需求观察与推断。** Koha 记录匹配的结果会影响是否覆写既有记录。离线分批演算能让馆员在正式暂存前核对证据，这是本项目的工作流推断，未进行用户访谈。验收覆盖两份文件同批审查、同号异题、等价 ISBN-10/13、无效项、缺失机构、错误 XML 和定位回溯。难点是区分书目记录身份与出版物标识，及在保留历史著录原文的同时识别可比较号码。

## V0 · 核心验证 / 实质迭代

负责人在 Linux / Python 3.12 上下载两份国会图书馆公开实例，使用两个独立库提取字段并转换。Sandburg 样本有首尾填充的 001、带尾冒号的 ISBN-10，换算得到 9780152038656。集合第 2 条有 001 却缺少 003。仅基于整串相等或仅匹配 001 会错失或误报线索。这两个发现直接进入输入与分组策略。

可在独立环境安装 `pymarc==5.3.1 python-stdnum==2.1`，运行 `python3 tools/reference_probe.py examples/sandburg.xml examples/loc-collection.xml`。输出记录源字节摘要、字段和结果。[V0 原始输出](evidence/v0-reference.txt)

## V1 · 完整业务闭环 / 实质迭代

实现命名空间解析、校验位、规范号码、机构控制号索引、直接证据分组、文本与 JSON 输出和退出码。原始值始终与文件/记录/字段对应。作者以 Linux / Python 3.12 执行 README 三条命令中的示例和测试，生成固定的样例结果。7 个用例覆盖真实 XML、跨机构/跨 ISBN 桥接、缺失和重复身份、恶劣输入、输出冲突及人工报告。测试先运行在缺少入口的目录里，记录 6 个失败，其余错误路径用例当时因 Python 自身以 2 退出而通过；实现后全部通过。[V1 运行](evidence/v1-session.txt) · [测试原始输出](evidence/v1-tests.txt) · [V1 输入和源码摘要](evidence/v1-sha256.txt)

V1 等待独立审查。预期后续重点为大批次资源使用、来源导出的格式差异，以及审查中确认的错误。
