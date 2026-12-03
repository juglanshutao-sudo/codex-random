# P05 期刊移动墙对账 · 独立产品评审

批次 20261202-88ba674b，create_batch。评审 /root/review_tools，回报 /root，未参与实现。初审提交 `311d36e5a6ea0cd81c410525cce00688c9cd9f0e`。逐项验证项目的 23 个文件与该 Git 树的 blob 摘要一致，在临时副本操作以下入口。

## 馆员能从交付件查到什么

```sh
python serial_wall.py samples/public-bundle.tsv samples/public-all.tsv --identity issn --as-of 2026-12-02 --start 2021-01-01 --end 2026-12-02 --out public-check
python serial_wall.py samples/scenario-old.tsv samples/scenario-new.tsv --identity same-package --as-of 2024-03-15 --start 2023-12-01 --end 2024-03-15 --out scenario-check
```

公开摘录 4 行对 9 行，输出 11 段（新增 4，共有 2，待确认 5），27 条复核项。把导出的 13 个 `source_row` 按 side/行号回到两份输入，以 TSV 独立解析原始字段，与 `sources.tsv` 的 fields_json 全等；另从实际输入字节算 SHA-256，与 run.json 一致。与随附四个结果文件逐字节相同。情景输出 13 段。单独看 Delta 全文，1 月 16 至 31 日少 16 天，2 月 1 至 14 日多 14 天，闰日多 1 天；摘要另有 106 天新增。按日历分别计天与导出一致。无效日期 `--start 2024-02-30` 退出 2，未建结果目录。源码的日期包络、按深度事件扫描与两个来源集合符合这些结果。

## 发现与初审判定

**相同纸本号掩盖了电子刊号替换，须修后复验。** 建两份只有表头和一行的清单。两侧出版物名均为 A，title_id 均为 a，print_identifier 均为 2049-3630，起日 2024-01-01，末日与墙留空，深度 fulltext。旧表 online_identifier=1476-4687，新表改为 2434-561X。三号均通过 ISSN 校验。用上例同包策略、结算日与末日 2024-03-01、起日 2024-01-01 运行。实际给出 `id:a unchanged 2024-01-01..2024-03-01 (61)`，两个刊号全并入一栏，review.tsv 只有表头。identities 仅在两侧全体 ISSN 完全不相交时标跨表冲突。馆员据交付件会跳过本应向供应商核实的在线版本变化。

复验须在两侧原行可追溯地指出同类有效号码变更，对身份未决段使用保守状态；一侧未提供电子号、另一侧补录且纸本号一致时应区别处理。覆盖范围为随包真实摘录、人工日期段及身份冲突。完整 BACON 服务会更新，本审查未重新取得全量快照，也未访问订户文章。

## 修订复验与签核

在修订提交 `aad07fd063312588e66f6b239ae683b7da660c65` 的核验副本重跑原反例，同包和 ISSN 两种身份策略均给出 61 天 uncertain。两侧各有一条 changed online_identifier，写明旧值 1476-4687 和新值 2434-561X。清空旧侧电子刊号、保留相同纸本号，两种策略均报 unchanged，复核项为零。公开摘录的重建与四个随附结果文件逐字节一致。

又运行 `python -B explain.py 报告目录 id:a fulltext 2024-02-29`，确认两条来源都进入 possible、两条 definite 均空，源行均附冲突原因。使用随附情景 `id:archive fulltext 2024-02-01`，得到 gained、2024-01-01 至 2024-02-14、支持 new:6；换成不存在的题名键或窗外日期均退出 2，分别提示题名缺失与超出日期窗。**最终判定：列出的身份反例、公开对账和单日追溯通过。**
