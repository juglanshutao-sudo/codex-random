# 最长吃子裁判席 · Longest Capture Bench

白兵 32 可以向左跳到 21，吃掉 27。裁判拒绝这一手，因为向右走 32×23×12 能依次吃掉 28、18。输入自己的国际跳棋局面，可以列出并列最长的全部完整线路，核对每一跃，存下接纳的走法后交给另一人重演。[实际拒绝输出](evidence/refusal.txt) · [接纳后的逐跃回放](evidence/replayed.txt)

## 从一盘棋开始

在本目录用 Python 3.10 或更高版本执行，运行与验证只需标准库。下列第四条创建新文件，路径须尚未使用。

```sh
python3 bench.py list samples/short.json
python3 bench.py judge samples/short.json 32 21
python3 bench.py judge samples/short.json 32 23
python3 bench.py judge samples/short.json 32 23 12 --save my-turn.json
python3 bench.py replay my-turn.json
python3 bench.py list my-turn.json
```

第二条返回 1，见证给出 32×23×12。第三条也返回 1，并指出仍能跳到 12。第四条返回 0，第一跃后的棋面仍保留 28 上的黑兵，第二跃后的待移除列表含 28、18。整手结算时这两格才变空，并轮到黑方。可将现有存档作为 `judge` 的输入，用 `--save another.json` 写出含下一手的新存档。

公开棋谱入口可直接查看一手实际的黑方连吃。程序从标准初始局面重新执完 H. Jansen 对 W. Wesselink 一局的前 18 个半回合。第 16 个半回合黑方从 19 经 28 到 37，两枚白子在整手结束时离盘。[节选存档](samples/jansen-wesselink.json) · [实际回放](evidence/game-ply16.txt) · [来源记录](SOURCES.md)

```sh
python3 bench.py replay samples/jansen-wesselink.json --ply 16
python3 bench.py list samples/tied.json --json
python3 bench.py list samples/blocker.json
python3 bench.py judge samples/transit.json 13 2 11
```

## 棋面、路线与结果

复制 [标准开局](samples/initial.json) 或 [四子题面](samples/short.json)。JSON 对象含 `turn`（`white`、`black`）和 `rows`（自上而下十个字符串，每串十格）。`#` 为浅格，`.` 为空深格，`w/b` 为白兵/黑兵，`W/B` 为白王/黑王。第一行第一个深格在第二列，深格按行从左到右编号 1–50。白方朝 1–5 前进，黑方朝 46–50 前进。输入的起始棋面为回合之间的状态，停在自身升王行的兵须写为王。可用 `-` 代替输入文件从标准输入读取。

`judge` 接受起点及**所有**落点。飞王越过的普通空格无需填写。由同一起点到同一终点的不同途径保留各自的线路。若有多条最大着法，允许任选。各种拒绝均会在存在合法走法时附一条接纳见证。JSON 的 `illegal_hop.step` 为从 1 开始的首段错误号，`must_continue` 会列出当前局部可跳落点。后者仍须参加全盘最长比较。

| 退出码 | 含义 |
| --- | --- |
| 0 | 列举成功、路线接纳或存档重演成功。无着可走时列举为空。 |
| 1 | 候选路线遭规则拒绝。 |
| 2 | 参数、棋面、存档或文件读写出错。已存在的输出文件受保护。 |
| 3 | 节点预算不足，输出 `incomplete`，可提高 `--limit` 重新运行。 |

`--json` 供脚本读取。存档格式 `fmjd-capture-bench/1` 只存起始局面和依次接纳的完整路径。重新打开时逐手核对并计算各帧和终局；`--ply N` 只过滤展示。黑白各行动一次分别计作一手。Python 调用者可用 `Position.read(data)`、`enumerate_moves(pos, limit)` 和 `adjudicate(pos, path, limit)`。后两者在预算不足时抛出 `BudgetExceeded`。

## 检查与适用范围

```sh
python3 -B oracle.py
python3 -B verify.py
```

正式引擎预计算 50 个深格的射线。搜索从每枚己子开始，逐条走到没有后续捕吃的叶节点，按吃子数筛选全盘最大值。兵在整手内保持身份。固定预算默认为每手 100,000 个搜索前缀节点，每个可动方起点也占一个节点。预算耗尽后不发出裁定。标准开局和合成残局均可输入，理论上的高分支局面可能需要更多时间和内存。

二维对照程序尝试每个候选落点，再数两个坐标间的占子。局部八格上穷尽一白二黑的位置、兵王组合及先行方，对照了 2,688 个局面。另以固定种子在全盘生成 600 个二至十子的局面。共逐条核对 17,493 条合法线路的落点、被吃格及回放前后物料变化。这个枚举范围只覆盖注明的子集。读取棋面会检查格色、数量和升王行，历史可达性须提供前史才能确认。裁判覆盖单手走法，棋钟、触子规则、比赛裁量与历史和棋由赛事系统处理。[原始自验输出](evidence/v1-checks.txt) · [阶段记录](STAGES.md) · [独立审查交接](reviews/README.md)

## 核对公开数字棋谱

```sh
python3 bench.py score samples/initial.json samples/chizhov-dan-gur.score
python3 bench.py score samples/initial.json samples/jansen-wesselink.score --save restored.json
python3 bench.py replay restored.json --ply 16
python3 bench.py score samples/ambiguous.json samples/ambiguous.score
```

`score` 读入标准局面或已有存档，再按先后顺序核对原谱。接受空白分隔的数字着法（如 `31-26 19x37`）及可选回合号（`1.`、`2...`）。连在着法前的 `1.31-26` 亦可。两格吃子记法只给起终点，程序搜索该回合所有合法路线，候选唯一时补全中间落点。三格以上的吃子串表示完整落点顺序。平走用 `-` 或 `–`，吃子用 `x`、`X` 或 `×`。谱文件可由 `-` 从标准输入提供。已有存档后续录时沿用局中轮次；从黑先自定义局面开始的第一回合标签是 `1...`。注释、结果标记、标签对和旁支须先从输入中移除。

H. Jansen 对 W. Wesselink 的 19×37 经 28，A. Chizhov 对 I. Dan-Gur 的 37×17 也经 28。两局都有实际复核输出。合成飞王题 `28x28` 有两个正确绕行方向，命令返回 1，列出各自被吃格，只在录谱者选择完整路径后才能续录。路径与当时局面冲突时，JSON 写明行号、半回合号、出错前盘面及全部可接纳替代着法。任何未完成的录入均不保存。[第一局](evidence/score-public.txt) · [1983 年实战](evidence/score-1983.txt) · [歧义示例](evidence/score-ambiguity.txt)

裁定精确落点时，拒绝结果的 `prefixes` 记录从起点至各段结束的前缀。每项含可接纳路线数、是否已完整、可续走的落点及一条兼容该前缀的见证。零条表示该前缀已无全盘合法续路；此时顶部 `witness` 给出与尝试路径一致最久的合法替代。标准开局 31→26→21 的前缀数依次是 2、1、0，第 2 段是多余落点。[前缀原始输出](evidence/v2-after.json)

```sh
python3 -B check_diagnostics.py
python3 -B check_score.py
```
