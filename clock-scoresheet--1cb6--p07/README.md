# 棋钟记谱 · Clock Scoresheet

从 PGN 复盘一局棋时，单看剩余时间很容易把加秒误算成思考时间。本工具保留每个数值的来源。逐手可以看原文行号、剩余棋钟、显式耗时、从相邻棋钟推得的耗时，以及只能按多手合计的区间。

在本目录使用 Python 3.10+，只需标准库。

```sh
python scoresheet.py examples/yyznGmXs.pgn
python scoresheet.py --game 1 -f csv examples/missing.pgn > moves.csv
python scoresheet.py --strict -f json examples/emt-conflict.pgn
python scoresheet.py --resolve-residual examples/residual.pgn
python -B -m unittest discover -s tests -v
```

支持多个对局、主线、嵌套变例的跳过、黑方先行的 FEN 节选和定时限或固定 Fischer 加秒。表格适合复盘，JSON 保留完整来源区间，JSONL 可逐局读取，CSV 可导入表格。正常返回 0，严格模式发现不一致或未知时限返回 1，输入错误返回 2。可从标准输入读取。项目解析 SAN 词法与注释，棋盘合法性应交由完整棋规引擎检查。

## 如何读一条记录

从同色上一次已观测的棋钟到下一次，经过 k 次本方行动，总耗时为「前一剩余时间 + k × 增益 − 新剩余时间」。对手时钟和分析变例独立于这个区间。若有多手、缺少逐手标记，默认仅给合计。`--resolve-residual` 会在其余所有手都带有效 EMT 且区间一致时，把非负余数归给唯一缺数的一手，并单独标注推断依据。示例中三手共用 15 秒，两个 EMT 为 2 和 4 秒，第三手可归因 9 秒。超过总量会报冲突。输入量化可用 `--tolerance SECONDS` 检查。百分秒或毫秒输入保留到微秒；表中十进制秒以文本输出。

默认对 Lichess 网络对局或 FEN 节选从双方首个实测时钟起算。首手不可推时保留未知。其他有基础时限的常规棋谱默认从声明的起始时间起算，两种策略可用 `--opening observed|base` 明确指定。多阶段、沙漏和缺少时间控制的棋局保留显式 EMT，同时标明时钟推算范围。

## 公开依据与差距

- Ironwood Chess 的产品更新记载了从 Lichess 棋钟和加秒补足缺失耗时的复盘需求。本工具补充了遇到缺钟、矛盾和无法归因时的区间证据。[使用情境](https://ironwoodchess.com/changelog/2026-10-29-pgn-move-timings/)
- python-chess 的 PGN 文档展示主线、变例和棋局树接口。这里以流式逐局与原始行号为重点，完整棋规、数据库编辑与通用 PGN 往返不在实现范围。[PGN 文档](https://python-chess.readthedocs.io/en/latest/pgn.html)
- Lichess 导出同时提供时限和逐手时钟，项目实际读取了两份公开对局。第一局共 37 个半回合，35 个可由相邻时钟推算；第二局共 74 个半回合，72 个可推算。公开棋谱按 Lichess 的 CC0 说明使用。程序和原创算例的许可见 LICENSE。[第一局](https://lichess.org/yyznGmXs) · [第二局](https://lichess.org/gyFeQsOE) · [开放数据库](https://database.lichess.org/)

## 验证与版本

V0 构造两套逐手时间产生同一不完整时钟记录，确定了逐手归因的边界。V1 完成带公开棋谱的导入、主线分析、报告与四种输出。V2 根据独立复现的矛盾例，加上多手 EMT 下界和总量检查，包括容差端点。V3 增加唯一余数的可选归因，并验证存在两个未知或矛盾时保留未知。第一份对局与缺测原始证据见 evidence，独立复验见 review。

[缺钟案例](evidence/example.txt) · [真实棋谱运行](evidence/real-game.txt) · [唯一余数示例](evidence/v3-residual.txt)
