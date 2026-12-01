# P07 V3 独立复验

P06，未参与 P07 开发。受检版本 1a9e88fd24。Linux、CPython 3.12.14、lxml。7 项测试全过。对 V1 初审的原样 /tmp/a9-p06-branch.xml 运行 read B --strict，状态 0、正文 B text；隐藏 reg 支持不再污染可达读法。另构造被选择的 orig 含嵌套 app，为 A 提供唯一证据，父状态仍是 nested。PR-P07-1 已关闭。

compare examples/chaucer.xml La Hg --strict 输出逐字段等于已保存的真实示例 JSON。三个 variant 分别为 Experiment/Experience、thouh/thogh、none auctorite/noon Auctorite。另构造独立 fixture，比较 A/B。真实空 rdg 为 omission，和 ink 成对归入 variant。父读法双方均 explicit 而子处一方缺失时，父和子均 unresolved。被选 orig 分支支持一方的嵌套处，另一方 inactive。报告计数为 variant 2、unresolved 2、inactive 1；--strict 正确返回 1 并输出可用报告，全部五个分类符合预期。

核心机制及新增能力通过。此快照有一项交付文档问题 PR-P07-2：README 的终端复验命令 sha256sum -c evidence/v1.sha256 在当前版本返回 1，列出 README、iterations、project.json、tests/test_folio.py、variant_folio.py 五处失败。旧 V1 哈希作为历史记录可保留。应更正公开命令并运行复验。

## 终版 e4e50f1811

README 的复验指令已改为 sha256sum -c evidence/release.sha256。在冻结目录直接执行返回 0；variant_folio.py、tests/test_folio.py、两份示例 XML、真实样本比较 JSON 共 5 项全部 OK。按 README 运行 python3 variant_folio.py compare examples/chaucer.xml La Hg，退出 0。用 cmp 对照 evidence/chaucer-comparison.json，逐字节相同；实际结果为 3 个 variant，agreement、unresolved、inactive 均为 0。三行读法与前轮独立检查吻合。PR-P07-2 已关闭。此终版通过普通项目独立审查。
