# P12 复式桥牌旅行表独立评审

初审由 /root/other_review 执行，未参与本项目开发。责任人 /root/p12。2026-12-02 UTC，Linux x86_64，Python 3.12.14。整仓版本及此目录可见的唯一提交 SHA 均为 `eca802989b22a27c2a5e0098ca0bd4a8efab26b2`。从仓库运行 `git archive eca802989b22a27c2a5e0098ca0bd4a8efab26b2:board-traveller--bcb7c28963--p12 | tar -x -C "$emptydir"` 后在隔离目录测试。该归档里已有 README、代码、样例与证据，尚无 project.json。

## 规则与已有依据

阅读 scoring.py 的定约墩分、倍数、成局门槛、超墩和罚分，及 traveller.py 的排桌约束、计划与成绩联查、比赛分与名次。核对 1 张实打牌的 MP 留空、PASS 得零原始分且参与比较、NP 排除的条件。运行 `python -B tests/risk.py`，12 条手算分数与平局向量通过。`python -B tests/acceptance.py` 七个测试方法通过。执行下列命令，九桌次报告逐字节与提交内证据一致。南北第 2 对得 4/6，东西第 2 对得 5/6。

```sh
python -B traveller.py score examples/movement.csv examples/results.csv --out reviewed.json
cmp reviewed.json evidence/v1.json
```

## 独立七桌对局

自建一场七桌单牌赛。先按牌分手算预期，再将各桌逐一与其余六桌比较，绝对较高得 1、同分得半分。输入可用以下命令从空目录复现（在已展开的项目内运行）。

```sh
python - <<'PY'
import csv
c = [('4S','N',11),('4S','N',10),('4H','S',10),('3H','N',10),('1C','W',6),('1C','N',6),('1C','N',5)]
for file, extra, vals in [('p.csv','vul ns ew',[('NONE',f'N{i}',f'E{i}') for i in range(1,8)]),('r.csv','contract declarer tricks',c)]:
    with open(file,'w') as f:
        w=csv.writer(f)
        w.writerow(('session round table board '+extra).split())
        w.writerows([('Club',1,i,1,*v) for i,v in enumerate(vals,1)])
PY
python -B traveller.py score p.csv r.csv --out report.json
```

|桌|南北原分|南北 MP|东西 MP|南北名次|
|---:|---:|---:|---:|---:|
|1|450|6|0|1|
|2|420|4.5|1.5|2|
|3|420|4.5|1.5|2|
|4|170|3|3|4|
|5|50|2|4|5|
|6|−50|1|5|6|
|7|−100|0|6|7|

整个表逐项断言通过，两个输入文件的 SHA-256 也与报告内记录一致。将第一桌 4S N 11 改为 4S N 14 后运行相同导出命令，退出 2，stderr 给出成绩表第二行及有效 0–13 墩。旧报告 SHA-256 在错误前后均为 `41427abf66f93e9f04fba3aa5ea947783f08b21d4b75fb754831807f8f204c39`（按上方 CSV 字段、顺序和 CRLF 记录生成）。

结论为当前版本通过公开用例和独立固定方向七桌验收，未发现需要项目责任人修正的计分问题。适用范围限于 README 约定的固定方向普通 MP；正式调整分、换向和跨场统一排名未被本次验证。若计分或导出代码变更，复跑七桌逐项值、非法 14 墩及旧报告完整性。元数据归档和阶段提交历史应由整批集成责任人据后续提交核对。

## V2 回归与 V3 更正操作的最终复验

整仓与功能冻结提交均为 `ea7956f06c697e5b98751fcfd9c37d0c068eb353`；期间此目录还有元数据提交 `fe87a33c9fb499d4f8e9deebfd993a378306e7b4`。复验人 /root/other_review，Linux x86_64、Python 3.12.14。从冻结提交用与初审相同的 git archive 命令导出到新目录。此次归档包含 project.json。V2 和 V3 的功能及证据在该目录同一个功能冻结提交中落盘。复读 corrections.py 对单据变化、同牌影响、名次与贡献分变化的计算。

- 重跑本文初审七桌独立脚本及 `python -B tests/risk.py`、`python -B tests/acceptance.py`、`python -B tests/seven_tables.py`、`python -B tests/correction_workflow.py`。12 条定约向量、7 项原验收、七桌双向分数及 4 项更正流程全部通过。14 墩错误后旧报告散列仍是上述 41427a…4c39。
- `python -B traveller.py compare examples/movement.csv examples/results.csv examples/corrected.csv --out check.json > check.txt` 后，用 cmp 分别对比 evidence/v3-correction.json 和 evidence/v3-correction.txt，两份均逐字节一致。
- 用初审七桌原输入另存一份 after.csv，同时把桌 1 的 4S N 11 改为 4S N 10，桌 7 的 1C N 5 改为 4S N 11，倒排七条数据行。运行 `python -B traveller.py compare p.csv r.csv after.csv --out delta.json`，新进程读取 JSON。桌 1、7 标成直接更正，另外五桌均为同牌传导，和改变成绩导致的成对胜负关系一致。按桌序新南北 MP 为 4、4、4、2、1、0、6；按南北编号新名次为 2、2、2、5、6、7、1。将桌 7 再改成 14 墩，命令退出 2，先前成功保存的 delta.json 字节未变。

最终判定通过。复验范围为固定排桌表的普通 MP 更正；仅倒排行序、直接更正同分、单据损坏、他桌名次变化和 NP 导致停排均包含在此次运行的工作流内。
