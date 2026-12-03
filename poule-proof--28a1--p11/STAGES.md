# 阶段记录

## V0 · 同分优先权会少算一胜吗

固定 [Alberta 转写](examples/alberta/bouts.csv) 的 10 场为条件。[试验程序](evidence/v0/probe.py) 比较两条路径：直接以得分高者算胜，与按逐场明确记录的裁判胜者算胜。事先判定标准为全组 10 胜、C2 一胜且 TS/TR 为 10/17、全组 TS/TR 为 68/68。

运行 `python3 evidence/v0/probe.py`，仅按得分找到 9 胜，显式胜者找到 10 胜，教材五行数字一致。V0 只检验单组核心风险，完整表格和封存决策在 V1 接入。[原始 stdout](evidence/v0/run.txt)

## V1 · 从两份抄录形成种子依据

完成 roster / bouts / paper 输入、原始行号定位、纸格双向重建、全组配对查漏、封存、精确跨组排序与待抽签区间。原文件、演示结果及端到端测试均位于本目录。

实际在项目根目录执行下列命令（各输出目录在执行前尚不存在）：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
python3 poule.py audit --roster examples/alberta/roster.csv --bouts examples/alberta/bouts.csv --paper examples/alberta/paper.csv --out evidence/v1/alberta
python3 poule.py audit --roster examples/mixed/roster.csv --bouts examples/mixed/bouts.csv --out evidence/v1/mixed
python3 poule.py audit --roster examples/alberta/roster.csv --bouts examples/errors/reversed.csv --paper examples/alberta/paper.csv --out evidence/v1/reversed
```

8 个 CLI 测试方法通过；含子用例的实际输入覆盖比分与胜者冲突、优先权、不完整纸格、同组重复座号与同行重录。Alberta 五人和混合组十三人分别完成 10、36 场。整场抄反的输入报告两处差异，返回 2，种子表只有表头。演示文件保留每次 CSV 和 stdout。[测试输出](evidence/v1/tests.txt) · [正常组](evidence/v1/alberta-cli.txt) · [跨组](evidence/v1/mixed-cli.txt) · [异常组](evidence/v1/reversed-cli.txt)

待办为独立审查、按实测缺口修正以及对照深化。

## V2 · 独立打开种子 CSV 也能看见复核程度

[独立评审](reviews/practical-v1.md) 用同一份逐场抄录，比较提供纸格与省略纸格两种情况。只改败方 4 剑为 1 剑仍符合普通胜场规则。仅据逐场抄录时旧版 CSV 只有“已定”，报告文字和 CSV 分发后失去联系。新版在种子表中加入 evidence 字段，独立表达“仅据逐场输入”或“逐场与独立纸格相符”。保留原 status 的抽签含义。

运行 `python3 -B -m unittest discover -s tests -v` 通过 9 项。按以下三种输入运行正常公共入口，前两次返回 0，第三次返回 2。未闭项为双份记录不一致时的查证优先级。

```sh
python3 -B poule.py audit --roster examples/alberta/roster.csv --bouts examples/errors/one_touch.csv --out evidence/v2/only-bouts
python3 -B poule.py audit --roster examples/alberta/roster.csv --bouts examples/alberta/bouts.csv --paper examples/alberta/paper.csv --out evidence/v2/matched
python3 -B poule.py audit --roster examples/alberta/roster.csv --bouts examples/errors/one_touch.csv --paper examples/alberta/paper.csv --out evidence/v2/conflict
```

[仅据逐场的导出](evidence/v2/only-bouts/seeds.csv) · [双份相符的导出](evidence/v2/matched/seeds.csv) · [冲突封存](evidence/v2/conflict/issues.csv) · [测试原始输出](evidence/v2/tests.txt)

## V3 · 两种记录分别会影响谁

增加 comparison.csv。全场的两份记录都完整，且只有一场出现差异时，先检验该场纸格中的胜负和得分能否互相成立，再用两套输入分别演算全场排名。列出当事人和名次区间发生改变的第三人。表内保留胜率、TS/TR、分差、起止名次及来源行。遇到多场差异、数据缺漏、纸格无法判读或两格均记为胜，则不作单场影响演算。特殊判罚一律回裁判。冲突不会产生已核种子。

实测中，整场抄反使 C4 的种子由逐场推算第 5 变为纸格推算第 4，两套分差均为 −6。评审给的单格改分只改变 C1、C2 的数据，双方区间未动。两场改动和缺一场均封存，comparison.csv 都只有表头。[三人受影响](evidence/v3/reversed/comparison.csv) · [两人分差变动](evidence/v3/one-touch/comparison.csv) · [多场边界](evidence/v3/multiple-cli.txt) · [缺场边界](evidence/v3/missing-cli.txt)

新增真实公开赛果核验，使用 2025 布达佩斯男子佩剑世界杯第 13 小组。首次转写时混入相邻表的数值，[首次对照失败记录](evidence/v3/transcription-check-before.txt) 保留了差异。重新核对 PDF 第 12 页 “Poule No 13” 的固定宽度文本后修正数据。复算 21 场、42 个镜像格，TS/TR 均 157；七行胜率、分差、得分和组内名次全部匹配，原表两个第 2 在本工具显示 2–3 待抽签。[更正后跑测](evidence/v3/tests.txt) · [赛果复算](evidence/v3/world-cup/report.txt)

```sh
python3 -B examples/budapest-2025/transcribe.py
python3 -B poule.py audit --roster examples/budapest-2025/roster.csv --bouts examples/budapest-2025/bouts.csv --out evidence/v3/world-cup
python3 -B poule.py audit --roster examples/alberta/roster.csv --bouts examples/errors/reversed.csv --paper examples/alberta/paper.csv --out evidence/v3/reversed
python3 -B poule.py audit --roster examples/alberta/roster.csv --bouts examples/errors/one_touch.csv --paper examples/alberta/paper.csv --out evidence/v3/one-touch
python3 -B poule.py audit --roster examples/alberta/roster.csv --bouts examples/alberta/bouts.csv --paper examples/errors/two_bouts_paper.csv --out evidence/v3/multiple
python3 -B poule.py audit --roster examples/alberta/roster.csv --bouts examples/errors/missing.csv --paper examples/alberta/paper.csv --out evidence/v3/missing
python3 -B -m unittest discover -s tests -v
```

以上历史命令的输出目录已保存。重放请将 --out 改为新的临时目录。当前 13 项公共入口测试通过。V3 审查由独立评审者记录。使用人仍需确认两份录入的独立性及赛事规则版本。
