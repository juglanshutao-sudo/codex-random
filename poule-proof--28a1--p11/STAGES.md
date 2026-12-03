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
