# 棋谱变例拆页：候选证据

2026-12-01。预研先读取本地 P08 草案，记录此处的资料和探查。远端登记后来由 13ce8dd 接纳，P08 序号 568，负责人 /root/p08。

## 谁会用、何时提出

- 2024-07-24，Daniel Gómez Mederos 要求将含众多格林菲尔德防御分支的一份 PGN 分拆为文件，并指出难以理解现有说明。这是第一人称的独立问题。[原帖](https://chess.stackexchange.com/questions/45961/how-to-use-extract-pgn)
- 2026-02-24，MadChess 作者记录实际工作流：在同一局编写多个带标注的推荐变化，再转换为每变化一局的派生数据库。其步骤还需要通过标签保存课程和书本来源页码。上述两文支持「拆分、保留来源」，练习卷分离解答是产品设计推断。[作者实操](https://www.madchess.net/2026/02/24/create-an-opening-repertoire-using-hiarcs-chess-explorer-pro-and-pgn-extract-exe/)

## 三个已读参照与对应差距

1. David J. Barnes 的 pgn-extract 手册。核读 splitvariants 和 dropply 两节。前者继承标签、重置结果并可限制变例深度，后者按固定半回合裁去前缀并写 FEN。本候选拟对每个变化单独确定分歧点，再配对题面、解答及原树索引。[官方手册](https://www.cs.kent.ac.uk/people/staff/djb/pgn-extract/help.html)
2. python-chess 1.11.2 文档。PGN 模型保留有序子节点，解析器会跳过未知标记，错误可进入 Game.errors。使用其可重建合法局面；「不静默截断」和材料重定位须由上层检验。[PGN API](https://python-chess.readthedocs.io/en/stable/pgn.html)
3. Chess-PGN-Trainer。作者说明可将变化当作独立题目、显示标注、控制深度并统计成绩。它侧重交互训练；本候选的产出是其他阅读器也可接收的空题面、原评注答案与定位清单。[项目说明](https://github.com/rodpolako/Chess-PGN-Trainer)

## 依赖和实测

本机原本没有 chess 模块。已获取 PyPI 发行物 chess==1.11.2，GPL-3.0-or-later，SHA-256 为 a8b43e5678fdb3000695bdaa573117ad683761e5ca38e591c4826eba6d25bb39。dependency.json 是发行元数据，压缩包和仅提取的依赖模块保存在本预研目录，勿整体加入项目。正式发行可用 requirements 中附哈希，预研副本可用于本机无网检验。[PyPI](https://pypi.org/project/chess/1.11.2/)

运行 PYTHONPATH=chess-1.11.2 python probe.py。result.txt 实录两个替代着落在各自父局面，使用独立 SAN 前缀重播确认了严格 FEN，使用子树主线重播确认终局。默认宽容行为会捕获非法 Bh3，却静默略过 wrong。后续应校验 movetext 全覆盖及括号、备注、结果边界，严格 FEN 保留双推后的目标格。测试应覆盖自设 FEN 黑方开走、王车易位、升变、吃过路兵、同局面不同路径、来源标签以及无解答泄露。未在此阶段实现打包程序。
