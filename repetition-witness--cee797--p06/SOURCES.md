# 来源与许可

- 规则依据为 FIDE 2023 国际象棋规则第 9.2、9.6 条。按自己的文字解释规则，未收入规则原文。[FIDE Handbook](https://handbook.fide.com/chapter/E012023)
- 合法着与棋盘状态依赖 Niklas Fiekas 的 chess 1.11.2。随附 vendor/chess/__init__.py 是未修改的该版本核心源码，SHA-256 为 1fde6a8e932508d14b31f6a584497b49c2969fc3c7cdc675347f819f0d667a5b，依据 GPL-3.0-or-later 分发。项目原创程序、测试和教学样例采用同一许可证。见 [COPYING](COPYING)、[库说明](https://python-chess.readthedocs.io/en/stable/core.html) 和 [PyPI](https://pypi.org/project/chess/1.11.2/)。
- 真实对局来自 The Week in Chess 的公开赛事记录，调查输入为 mliebelt/pgn-parser 测试夹具第 10 局，2020-05-19，Lindores Abbey Prelim，第 2.4 轮，Daniil Dubov 对 Hikaru Nakamura，全谱结果为和棋。该仓库许可证为 Apache-2.0，未找到针对这份第三方棋谱数据库的单独转授权。本项目仅保留事实性最小复现窗口，从全谱第 66 半回合起的局面及其后 10 个 SAN 着，标签自行重写，片段结果标为 *。没有复制整库、整局、棋手评注或文字编排。[夹具固定版本](https://github.com/mliebelt/pgn-parser/blob/111b25c5e8a37aa4050867de7cf75427009806e3/test/pgn/twic-01-232games.pgn) · [仓库许可](https://api.github.com/repos/mliebelt/pgn-parser/license)
- 原创部分包括主线词法读取、历史等价类索引、证据表、拟走核查、CLI 和回归用例。用于基线重放的 PGN 读取器、规则布尔函数来自 chess 库，生产着法合法性亦依赖该库，因此真实语料对照检验的是证据索引与主线读取的一致性，不构成两套独立规则引擎的验证。手算马往返、过路兵与易位权反例另行覆盖关键语义。
