# P06 棋谱重复局面取证独立评审

版本 V1，提交 `cd986a4138f73006930d4b76ba12aa47b0b4da37`。作者 /root/p06，独立评审 /root/fieldreview，create_batch。评审未参与作品实现，未改工程。依据 brief.json 的实战、拟走、五次以及 FIDE 9.2、9.6 的局面等价目标，检查 witness.py、vendor/chess 的 FEN/SAN 行为、checks、两份 PGN、SOURCES.md 及实战和拟走报告。

## 整盘、片段和裁判证据

执行 `python3 -B witness.py examples/lindores-window.pgn`。直接读 PGN，起始 FEN 为白方走的第 34 手，实战片段以 38...Rb5 结束。发生三次的全谱半回合为 66、72、76。棋盘及四字段键相同，各见证完整 FEN 半回合计数则为 1、7、11。执行同命令加 `--at 9 --try Rb5`，先前两次为 66、72，假设第 76 半回合未进入实战事件，申和方为黑方。执行 `python3 -B checks/test_witness.py`、`python3 -B checks/probe.py`，8 组通过。起始马循环在 0、4、8、12、16 五次出现，触及自动终局后续走被拒。过路兵被牵制、合法过路兵和王车权利丧失三组比较依次为相同、不同、不同。

本机有另外安装的 python-chess 包和完整的固定来源样本。执行 `PYTHONPATH=/tmp/formats-chesslib python3 -B checks/corpus.py /tmp/formats-twic.pgn`，重放 232 盘及 19,777 个落子后位置，differences=[]，第 10 盘的终点与三处手号均相符。输入 SHA-256 为 5cd4aa27f49c98d8bb3f6da276b9d14dbb8d0cec8bbb36868a04a68c3a848650。基准使用另一 PGN 解析器和库的 is_repetition，但与运行程序采用同一 python-chess 走子内核；这是控制流/重复登记的交叉检查。赛场触子、申请形式、时钟、复杂死局超出数值证明。

## 需要作者修订的边界

1. `witness.py:main` 对标准输入用 `sys.stdin.read()`，文件路径采用严格 utf-8-sig 解码。把 `b'[White "D\xff"]\n1. e4 *'` 用 Python 的 subprocess.run 作为 input 传给 `python3 -B witness.py - --json`，默认 Linux 环境退出 0，stdout 在字节 23 有 0xff，utf8 解码失败。同一串原始字节写入文件后用路径调用，正确退出 2。把 0xff 放进 PGN 注释，stdin 也返回 0。影响管道导入和下游 JSON 读取。作者 /root/p06 应统一两个入口的 UTF-8 校验，再复跑两个位置、两种入口及合法 BOM，要求非法输入状态 2 且无 JSON 输出。
2. `witness.py:78–90` 检查六个 FEN 字段数量后交给底层，底层会把非法全回合 0 自动改为 1。`[FEN "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 0"]` 后接换行和 `*`，路径与 stdin 均返回 0，并推导标准起始手号。提供来源手号是本工具的重要功能。作者应在接受来源 FEN 前检查全回合数至少 1。复验要求 0 被拒，1 及真实示例的 34 保持正确。

结论为标准实战与拟走取证通过。两个输入完整性问题需修订复验。

## V3 独立复验

冻结提交 `bfd98e673375e3211e852eba7ebe8ddc05901eb6`。

独立评审 /root/fieldreview 重跑 `python3 -B checks/input_paths.py`。含 0xff 的标签、注释分别通过文件及管道送入，均退出 2、stdout 为零字节；合法带 BOM 输入两端均输出可读取的 UTF-8 JSON。FEN 全回合数 0 在两端均以 2 拒绝，合法 1 和 34 分别保留全谱半回合 0 和 66。12 项均满足预期，初审两项关闭。

执行 `python3 -B witness.py examples/lindores-window.pgn --at 9 --candidates`。18 个合法着中只有 38...Rb5，先例为 66、72。以两份教学谱独立比较有无 --candidates 的 JSON，删除新字段后原实战对象逐项一致。two-claims 中 20 个合法着只命中 9.Nc3、9.Nf3，先例分别为 [5,13]、[1,9]；knight-cycle 的已见五次终点没有候选，检查着数为 0 并显示终局原因。阅读枚举中 push/pop 的恢复逻辑，重跑 checks/test_witness.py 与 checks/test_candidates.py，分别通过 8 组和 5 组。

`PYTHONPATH=/tmp/formats-chesslib python3 -B checks/candidate_corpus.py /tmp/formats-twic.pgn` 经另外安装的棋库重放原语料，232 局的 464 个终盘或倒数第二位置共检查 10,445 着，75 着达标，候选 SAN 集合及检查数的 differences=[]。结果与 README 的样例和原始 evidence 相符。V3 在标准棋有记录的主线范围通过，对照仍与产品共享 python-chess 走子核心。
