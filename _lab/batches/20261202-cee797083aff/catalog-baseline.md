# 20261202-cee797083aff 项目元数据与公共整合

## 作者交付

每项在登记所列目录保留 README.md、project.json、可运行源码和真实证据。project.json 使用 UTF-8 的 JSON 对象。各项目目录位于仓库根或 projects/ 下一级。下一层目录不会被现有生成器发现。

| 字段 | 填法 |
| --- | --- |
| batch_id、project_id、slot、path、owner | 20261202-cee797083aff，20261202-cee797083aff-Pnn，Pnn，仓库相对项目路径，实际责任人。ID 与登记一致。 |
| title、category | 读者能辨识的名称和单个 A–G 字母。A 视觉与交互、B 完整游戏、C 实用软件、D 创作工具、E AI 工作流、F 工程与科研、G 基础系统。 |
| purpose、main_user_action、core_mechanism、technical_form、keywords | 写明目标用户、实际操作、实现机制、交付技术形式。core_mechanism 会直接作为索引摘要，适宜一句话写出动作、机制和结果。keywords 用字符串数组。 |
| status、version | 实际状态、当前代码或发布版本。公开页面照录 status，待审和已验收按真实进展填写。 |
| run、demo、review | run 是从项目目录出发的可复现命令，注明依赖和示例。demo、review 各用一个项目相对的实存文件路径，例如 evidence/sample.png、reviews/README.md，避免 URL、行号、片段、查询参数。多个评审报告从入口链接。 |
| verification、source_binding 或同义结构 | 指向测试命令、输入、结果、制品、审查记录及所验证的源码提交或有明确定义的内容哈希。README 可说明复现、成果、限制及引用。无须给包含其自身的整个目录编造自引用提交。 |

title、category、core_mechanism、status、project_id、version、review、demo、run、batch_id、keywords 是现行 catalog 直接读取的字段。不应写入输出专用的 source_sha256 或直接编辑派生行。源码中的其他字段可用于项目与批次报告。生成器自己计算 source、source_sha256、path。

## 本批负责人整合

1. 登记分支使用 lab/coordination，仅写 registry/20261202-cee797083aff/。正式槽位只数形如 registry/<batch>/P01.json 至 P16.json 的路径。events/ 保留历史，分配 claim_sequence 时须纳入历史事件，不能以槽位个数推算。基线 697d5898b1570c89038061b6f876ab156314854d 有 70 批、1,120 个正式槽位，含历史的最大整数序号 1139。每次事务在新的远端头上重算。协议字段与短事务规定见 v4 的 3.2–3.4。
2. 单位负责人合入最新 main 时，保留原生成器。当前 non-cone sparse 模式配置已包括 /README.md、/*/project.json、/*/README.md、/projects/*/project.json、/_lab/catalog/**、本批目录和元数据。它读取源文件；对 /*/README.md 的匹配会下载现代项目 README，但只在对应项目没有 project.json 时用作历史索引。若最新 main 后续出现 projects/README.md，其历史收录规则也与原生成器一致。用 git ls-tree -r 核实工作区源项集和最新交付树源项集一致，将尚未提交的新项目加入预期。
3. 只读计算可从仓库根用 PYTHONDONTWRITEBYTECODE=1 python3 载入 runpy.run_path('_lab/catalog/build.py')['records']()。项目与证据落盘、远端变化已整合后，运行 python3 _lab/catalog/build.py，然后 python3 _lab/catalog/build.py --check。README.md 和 projects.json 同时由该生成器写出。检查新的项目 ID 无重复、浏览/审查链接真实、原条目齐全；根 README 在现有项目索引链接附近加本批报告入口，保留上方手写的模式和角色说明。重复运行应没有新差异。
4. main 基线 1ae619a2ca54a976ea9fa0d289d1cafdba5eaf9b 的源集合及仓库已存索引均为 1,183 路径（1,120 份 project.json，加 63 篇历史 README；70 批）。原生成器重读发现两份规范元数据早已更新，旧索引只在这两行的 version 和 source_sha256 过期。branch-goban--789b--p08 从 V3 到 V4；projects/ledger-ctc--3eeb--p15 从 94b8230e… 到 34e191a7…。完整派生应自然校正，不必修改这两项源码。若基线保持不动，16 项全部落地时总计 1,199 行、1,136 份 project.json、71 批。并发时以实际合入基线重计。
5. 普通推送后读取远端分支提交及关键 blob（源码、project.json、入口、评审、目录索引与批次报告），记录实际读回版本。严格区分完成研发、独立终审、分支保存、main 合入和远端回读状态。若远端推进，保留新记录并在最新基线重新生成。
