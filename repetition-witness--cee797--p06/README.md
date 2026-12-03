# 棋谱重复局面取证

给裁判培训和棋谱编辑使用的离线命令行工具。输入一盘标准国际象棋 PGN，查看哪一方在何处具有三次重复的局面依据，或在走子前验证所提着法。每处证据保留输入片段半回合、按起始 FEN 推算的全谱半回合、SAN 和完整 FEN。

## 从真实对局开始

在本目录执行，需要 Python 3.10+，无须安装依赖。

```sh
python3 witness.py examples/lindores-window.pgn
python3 witness.py examples/lindores-window.pgn --at 9 --try Rb5
python3 witness.py examples/knight-cycle.pgn --json
```

第一条重放 2020 年 Dubov–Nakamura 的第 34 至 38 回合。完整棋谱的第 66、72、76 半回合轮到白走，三次局面相同。第二条停在黑方第 38 手之前，列出拟走 Rb5 的两次既有证据（66、72）及假设局面（76）。拟走不写入棋谱。第三条教学样例从标准开局往返四趟，在第 16 半回合达到五次自动和棋。可直接对照 [实战报告](evidence/real-game.txt) 和 [拟走报告](evidence/intended.txt)。

## 在指定手数查找所有拟走申和着

裁判训练时可先停在一方落子之前，枚举轮走方全部合法着。无需预先知道应当尝试哪一步。

```sh
python3 witness.py examples/lindores-window.pgn --at 9 --candidates
python3 witness.py examples/two-claims.pgn --candidates --json
```

在第一个片段的黑方第 38 手前，18 个合法着中，只有 **38...Rb5** 会回到实际出现过两次的局面。对照两份既有 FEN 后，再核对拟走后的假设 FEN。第二个教学局面的当前实战状态已出现三次，白方还有两种可事先申和的拟走着。9.Nc3 引用半回合 5、13，9.Nf3 引用 1、9。当前局面的申和方、每一步的先前证据以及落子后的预计次数均可单独核对。见 [真实对局候选报告](evidence/v3-lindores.txt) 与 [双候选练习](evidence/v3-two-claims.txt)。

JSON 的 `candidates.legal_moves_checked` 是实际检查过的合法着数，`matches` 列出具有至少两次已知先例的走法。每项均附 `prior_witnesses` 与 `hypothetical`。如果实战已触发五次重复等可检测终局，`terminal_reason` 给出原因，候选搜索结束。片段开始前的历史缺失时，空候选表只表示现有棋谱未能证明拟走申和。

## 换成你的棋谱

```sh
python3 witness.py your-game.pgn
python3 witness.py your-game.pgn --at 24 --try Nf3 --json
cat your-game.pgn | python3 witness.py -
```

文件与管道均严格校验 UTF-8，可带 BOM。非法字节与 FEN 全回合号 0 会返回状态码 2，标准输出为空。输入单局、标准 SAN（含必要的将军、将死标记）。支持 FEN、自定义起点、标签、注释和嵌套变例，仅读取主线。可以直接输入没有标签的着法串。若给出终局标记和 Result 标签，两者必须一致。非标准变体、非法 SAN、错误括号、空着和已知规则终局后的续着会报错并以状态码 2 退出。指定 --at 时仅校验至该局面所需的着法，片段起点编号为 0。开局标签资料只做显示，棋谱行棋号从实际棋盘推导。

## 如何读证据

- 同一类局面包含相同棋子布局、轮走方、有效易位权和合法过路兵目标。将王暴露于被将军的过路兵吃法无效。王车移动后回到原位也不会恢复易位权。
- 完整 FEN 中的回合数、半回合计数和无法合法吃取的过路兵格可以不同。JSON 的 `position_key` 保存用于比对的四个实际字段。
- `current.witnesses` 是该局面已出现的所有证据。`events` 按时间列出每处三次及后续出现，达到五次单独标记。`intended.prior_witnesses` 只有已经走过的位置，`hypothetical` 单列假设位置。
- FEN 起点之前没有逐着记录，即使 FEN 记载了回合数也无法推断先前出现次数。此时报告的是可证明的下限。实际规则还要求申和程序、时钟与触子等条件；PGN 也可能记录协议和棋、认输或超时。本工具回顾棋盘上的规则条件，不推断当场裁判裁决。
- 对局面终止的检测包括将死、逼和、一般子力不足、七十五回合和已见五次重复。复杂封锁形成的死局需要裁判另行判断。回顾某个实战终点时，“拟走”提供棋盘反事实，仅适用于对局当时仍进行中的场景。

## 验证与复现

```sh
python3 -B checks/test_witness.py
python3 -B checks/probe.py
python3 -B checks/input_paths.py
python3 -B checks/test_candidates.py
```

公开多局样本仅用于另行复核。开发对照需要另装 chess==1.11.2（含 PGN 模块），在此脚本执行环境中可见。

```sh
python3 -m venv /tmp/repetition-witness-check
/tmp/repetition-witness-check/bin/pip install chess==1.11.2
curl -L https://raw.githubusercontent.com/mliebelt/pgn-parser/111b25c5e8a37aa4050867de7cf75427009806e3/test/pgn/twic-01-232games.pgn -o /tmp/twic.pgn
/tmp/repetition-witness-check/bin/python checks/corpus.py /tmp/twic.pgn
/tmp/repetition-witness-check/bin/python checks/candidate_corpus.py /tmp/twic.pgn
```

核对方法、样本边界、来源许可和每轮实测见 [来源](SOURCES.md) 与 [迭代记录](ITERATIONS.md)。
