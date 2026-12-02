# P01 冻结版复现与反例 · 评审 C

**结论：在声明范围内复现。** 在 Linux x86_64、Python 3.12.14，从提交 `0b697bb7f733b44ad19645ac619c5c38d52bda86` 以 `git archive <commit>:fossil-last-bed--4e21931763--p01` 解入新临时目录。所有命令的当前目录均为该冻结副本。作者源码未改。

1. 运行 `python lastbed.py data/effort.csv data/fossils.csv`、空发现输入、`python pilot.py`、`python study.py --out rerun/study`、`python verify.py`。独立从演示输入获得末现 32.5 m，两个上界为 47.262001587091 m 与 100.516679892425 m。24 个方法/条件格、144,000 条配对记录、12 个漏覆盖样例全部通过。重跑的 coverage.csv、maxima.csv.gz 和 counterexamples.json 逐字节相同。
2. `python make_plate.py` 重建 HTML，`python snapshot.py` 在本地回环服务器启动 Chromium，实际切换 8/20 次发现、读取 CSV、检查 390 px 无横溢。HTML 及两张重截 PNG 均与冻结对象逐字节一致。
3. 新反例以同一均匀位置为八次发现的共同中心，每次平移 0.00025 个归一化单位并循环取模。因此每个点边际仍均匀，层位互异，分层有效努力完全已知，剖面内发现高度高度相关。100,000 个等间隔中心下，名义 95% 方法覆盖 31.409%；相同 n 的独立均匀采样用固定种子 91731 得到 94.914%。一组末现 20.1404 m，实际 CLI 给出上界 29.2885 m，真终点 80 m。这个结果定位到条件独立假设，不能把同层附近的多件标本按独立发现数解释。实验自身限定了独立发现，因而核心主张成立。

从冻结目录运行 `python /绝对路径/reviews/P01/repro/counterexample.py`。实现与原始输出见 [额外实验](repro/counterexample.py) 和 [结果](repro/counterexample.txt)。
