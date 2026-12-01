# 独立项目审查

评审任务为 `/root/review_repro`，未参与实现。审查版本 `f826bd8`。环境为 Linux、Python 3.12.14 标准库。检查登记和资料声明、CLI、状态转移、独立公开比赛对照表、源行追溯及失败时的断点。在提交副本的项目目录运行。

```sh
python -B verify.py
python -B basepath.py examples/DET198404100.EVA > ../real.txt
cmp ../real.txt evidence/real-trace.txt
python -B basepath.py examples/DET198404100.EVA --game DET198404100 --json > ../real.json
python -B basepath.py examples/cut.EVN --strict > ../cut.txt
cmp ../cut.txt evidence/cut-trace.txt
python -B basepath.py examples/DET198404100.EVA --game absent
```

```text
Ran 8 tests in 0.048s
OK
Verified 73 published plays, including every runner ID before/after, every out and all 6 runs.
EXAMPLE | observed runs (visitor/home): [0, 1] | cut halves: 1
L3 1V S7.1X2(7E4): CUT unsupported advance '1X2(7E4)'
L4 1V HR: SKIPPED after L3
L5 1H HR: 0 out, - - - -> 0 out, - - - | RUN other
cut_exit=1
absent game 2 basepath: game 'absent' not present
```

两份文本与归档逐字节一致。重新打开 CLI 导出 JSON，逐条读取源文件 `lines[run["line"]-1]` 并比对事件；比赛得分为 [1,5]，六个得分源行是 [54,59,59,59,65,80]，均匹配。真实比赛文件 SHA-256 起始十二位 `0256c8ca9dc7`，已解析参考表起始十二位 `0c6b350395e7`。使用两份仓内文件检验，不覆盖整个赛季。

## 待修正与复验

1. **跑者超越仍被认定为确定结果。** 保存下列输入为 `../pass-runner.EVN`，运行 `python -B basepath.py ../pass-runner.EVN --strict`。L4 一垒跑者经过仍占二垒的前跑者抵达三垒。输出接受此状态，L5 随即将四分计入确定得分。该矛盾超出工具可可靠裁定的范围。应在原子移动中核对仍安全的跑者相对次序；越过仍在垒的前跑者应截断，半局余下行动跳过。负责人 `/root/p06`，待复验该夹具及合法多跑者同步推进。

```csv
id,CROSS
play,1,0,lead,,,D
play,1,0,trail,,,W
play,1,0,batter,,,S.1-3
play,1,0,next,,,HR
```

```text
CROSS | observed runs (visitor/home): [4, 0] | cut halves: 0
L4 1V S.1-3: 0 out, trail lead - -> 0 out, batter lead trail
L5 1V HR: 0 out, batter lead trail -> 0 out, - - - | RUN lead, batter, trail, next
exit=0
```

2. **CSV 多行记录使来源行偏移。** 保存下列四个物理行为 `../multi-line.EVN`，执行 `python -B basepath.py ../multi-line.EVN`。CLI 识别带引号的换行，但随后把物理第 4 行的 HR 标为 `L3 1V HR`。这种输入在其解析器中被接受，会让资料员定位到注释续行。负责人 `/root/p06` 应跟踪物理记录首行，或对不支持的多行记录明确报错，并分别验证文本、JSON 和错误来源行。状态待复验。

```csv
id,MULTI
com,"abc
def"
play,1,0,b,,,HR
```

归档的真实比赛和截断例均通过。现有矛盾推进可污染整局已确定得分，源行也存在可复现错位，普通项目验收需待以上问题闭环。
