# 实现与复核记录

| 阶段 | 目标与变更 | 实际结果 | 当时剩余差距 |
|---|---|---|---|
| V0 | 试验在格式码中间跨越标签的单词。 | 朴素 itertext 产生 Un<b>lock</b>；按 TMX 区分代码与 tail 还原 Unlock。见 probe.py 和 v0.txt。 | 需完整同单元配对与排序。 |
| V1 | 引入逐 TU XML 读取器、有界堆、双向精确/模糊查询及原子 JSON/TSV 导出。 | 9 项测试通过。真实 LibreOffice 文件 46 单元 46 对，Help menu 定位到 TU 7。V1 冻结 057a81fe28。 | 独立评审指出同类型 prop 没有保留语言。 |
| V2 | TU 和 TUV 的每个 prop 保留显式 lang、o-encoding。新测试输入两个同类型不同语种的来源元数据，再回读 JSON 和 TSV。 | 修复前可重复 KeyError: lang；改后 10 项全过。见 v2-before.txt、v2-tests.txt、v2-sources.sha256。 | 源子流虽已导出，却无法用其中的标题找到记录。 |
| V3 | 新增 main/subflows/both 检索范围、命中坐标、仅含图示标题的翻译单元；TSV 采用 CRLF 记录边界以保留字段内回车。 | 13 项测试全过，涵盖反向子流、标题换序、实际 XML 坐标反查、裸回车与制表符回读。演示的 Filter diagram 在 TU 1 子流 2 和 TU 2 子流 1 找回，正文匹配为 0。 | TMX 的目标不同子流可有不同顺序；报告保留完整候选供译员确认。 |

## 真实语料中的近似误匹配

在随附 CG6400-cs.tmx 执行下列命令。门槛 0.2 找到 TU 7 的 Help menu（1.000000）与 TU 6 的 help, getting（0.307692）。后一个是求助主题，与菜单标题用途不同，两句共有的前缀抬高了短句分数。把门槛提高到默认 0.45 后仅保留 TU 7。此案例说明为何报告同时给出方法、分数、完整原译对与出处；未用该例推断通用准确率。

```sh
python3 concord.py examples/CG6400-cs.tmx --from en --to cs -q 'Help menu' --mode fuzzy --min-score .2 --limit 6
python3 concord.py examples/CG6400-cs.tmx --from en --to cs -q 'Help menu' --mode fuzzy --min-score .45 --limit 6
```

目标语标签按文件实际值匹配；三元组只量度拼写相似性。重复检索大型文件会再次顺序读取，没有跨查询索引。对照 OmegaT 的多语言参考与 Translate Toolkit 的阈值检索，本项目集中于离线候选定位和可重开的证据导出。
