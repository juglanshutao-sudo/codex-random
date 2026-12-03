# 规则依据与立项参照

查阅日期为 2026-12-03。FMJD 附件 1 的 2.6–2.8 规定格号及标准开局，3.4–3.9 说明平走和升王，4.5–4.15 说明连续捕吃、延迟移除、最长义务、王兵等权及途中到达升王行。原文对走法裁定给出明确标准。项目据此推断，提交者需要看见具体反例线路，才能找出拒绝源于路径本身或全盘更长线路。未做赛事裁判员访谈。[FMJD Annex 1](https://www.fmjd.org/docs/Annex_1.pdf)

FMJD 托管教材 S2 “The opening of the game” 的 “Opening traps”（印刷页 41、PDF 第 42 页）第 3 题摘录 H. Jansen 对 W. Wesselink 的公开棋谱。项目将前九个回合的事实转录为 18 个数字路径；原谱 8…19×37 的中间落点 28 由程序复原，重演实际吃掉 23 和 32。标准初始局面依据附件 1 的 2.8 建立。短路、同长、阻挡、途经底线及生成的对照局面均为项目自制合成夹具。没有复制课文、评论、图形或教材版面。[FMJD 教材，Opening traps](https://www.fmjd.org/downloads/Course/en/Exercise_3.pdf#page=42)

| 实际查阅 | 参照中的做法 | 本项目的对应设计与差距 |
| --- | --- | --- |
| [Terrace Herd README](https://github.com/juglanshutao-sudo/codex-random/blob/main/terrace-herd--ef739a--p10/README.md)，blob `3cd92cb` | 每手可选跳一次，残局附前史，独立 Python 枚举各防守分支；回放会重走各步。 | 采用独立枚举及存档重演，国际跳棋的全盘最大值由整手多跳产生。已附一条公开实战前史，合成规则题的历史可达性未证明。 |
| [Branch Goban README](https://github.com/juglanshutao-sudo/codex-random/blob/main/branch-goban--789b--p08/README.md)，blob `d40b14c` | 可指定分支和节点检查提子后的局面，导出独立谱再读入。故障分支标明位置，命令返回区分规则错误和结构错误。 | 将定位细化到一手内的落点段，区分规则错误、格式错误及预算耗尽。存档支持单线。 |
| [Seed Court README](https://github.com/juglanshutao-sudo/codex-random/blob/main/seed-court--d389ba24--p10/README.md)，blob `6bc9998` | `replay --at 4 --why` 可查看历史位置的备选动作，棋谱只保存规则版本、起点与选择，重开逐步校验。 | 保存格式版本、起始局面和完整落点路径，读取时重新裁定。回放展示吃子和暂留棋面；现有历史手的备选线通过相应起始棋面列出。 |

运行环境实测 Linux、CPython 3.12.14，Python 标准库由 PSF License 许可。引擎、验证代码、中文说明和合成夹具由本项目编写。未引入外部程序包或复制既有项目源码。所链第三方资料及其版面权利归各自权利人。

V3 另查同一教材印刷页 41（PDF 第 42 页）的第 7 题，记载 A. Chizhov 对 I. Dan-Gur（1983）的开局。新增样本 [chizhov-dan-gur.score](samples/chizhov-dan-gur.score) 按原谱逐回合选录双方前十回合共 20 个着法事实，保留来源将第十回合白方记为 37×17 的简记。附件 1 的 8.1–8.2.3 说明格号记谱、起止方格及平走/吃子的符号。两格简记可能对应多条完整着法，软件仅在全盘合法集合可唯一还原时接纳。教材该条仅标双方与年份，赛事名称、轮次及场地无从确认。样本只保存棋步事实，重新排版数字；教材的文字讲解、插图与版面版权归原权利人。[FMJD 教材第 42 页](https://www.fmjd.org/downloads/Course/en/Exercise_3.pdf#page=42) · [FMJD 附件 1 记谱条款](https://www.fmjd.org/docs/Annex_1.pdf)
