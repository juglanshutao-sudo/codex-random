# P08 独立终验 · 通过

评审人 /root/p06，2026-12-03 UTC。核验的完整快照为 `9c1d6babfb3c9f2b01bbe3f6c603918b1aff104f`，P08 子树为 `046c5a1994d728902e352af9a8b7e0515eb9da37`。用 Python 校验只读对象 SHA-1 后把该子树逐文件解到空的临时目录，所有命令在其中运行。核对了 V3 清单内全部 26 个文件的 SHA-256，其中 flow.py 为 `b0cd40d02fcd385e5a50b60c9cfe19c5150139e6043255886879dc0cfa0e40e2`。PDF 依赖版本为 pypdf 6.21.4。

## V1 问题复验

- P08-U1 已修正。重放原七试样探针，15、25、35 击含水率为 40、5、35% 的那份试样进入 HOLD。30 个百分点反转的两个测量行是 18、19。在单试样演示中为 3、4 行，罐号 L25、L35。复测清单保留两罐、击数、两含水率、上升幅度、1 pp 本地门槛和复测动作。诊断读数 26.026921% 仍可追究；正式 LL、PI 留空，PL=19。
- P08-U2 已修正。教材试样未测 PL，终端明示无测量行，并列出同试样上下文 2、3、4 行。retakes.csv 中 measurement_lines 空、context_lines 为 2 3 4。缺项没有被错误归到任何一个液限罐上。

## FHWA 1624 实表

先在官方空白表确认 LL 侧的击数、罐号及 A=湿总重、B=干总重、D=空罐，PL 侧首行是罐号。原 PDF 的 SHA-256 为 `b3a1ba76caf06c7151e3eb0745c3b123f41c279a1c30b65106f3b1bb920ba6e8`。对随附教材表单重新导出，标准化 CSV 的三罐与教材原始记录逐值相符，三点独立 OLS 读数 35.373053009%，与表载 36.3% 的差为 −0.926946991 pp。将标准化 CSV 再次送入 CLI，ledger.csv 与原 PDF 路径输出逐字节一致。[官方工作表](https://highways.dot.gov/sites/fhwa.dot.gov/files/docs/federal-lands/materials/forms/13026/1624_02-07.pdf) · [教材印刷页 122](https://www.fhwa.dot.gov/pavement/materials/hmec/pubs/module_b/lab_manual.pdf#page=122)

另用 pypdf 把以下手填数写到原 PDF 的实际行列位置，按控件矩形坐标选中左右表格；独立于作者的字段映射表。选中 Method A、样本号 INDEPENDENT-FORM，以 `python3 -B flow.py blind.pdf out-blind` 导入。质量列单位均为 g。

| 类型 | 罐号 | 击数 | A 湿总 | B 干总 | D 空罐 | 程序核得含水率 |
|---|---|---:|---:|---:|---:|---:|
| LL | L-A | 35 | 49.60 | 40 | 10 | 32% |
| LL | L-B | 25 | 66.00 | 52 | 12 | 35% |
| LL | L-C | 15 | 79.80 | 63 | 21 | 40% |
| PL | P-A | | 33.80 | 30 | 10 | 19% |
| PL | P-B | | 45.25 | 40 | 15 | 21% |

五个测量行全部正确映回相应控件（标准化 CSV 行 2–6）。实测 READY，LL25=35.116289845%、PL=20%、整数 LL=35、PI=15，清单仅有表头。该试验同时覆盖塑限极差恰等于 2 pp 的放行边界。

## 导出与复测清单

交班样例中 CUT-5 的外推标在 7–9 行，PL 极差标在 10、11 行，包含 C14=20%、C15=24%、极差 4 pp、门槛 2 pp。CUT-4 的整数 LL/PL/PI 为 36/23/13；CUT-6 的实测 NP 单独保存。实际重开三组输出，worksheet 5 件、reversal 4 件及 shift 5 件均与冻结目录中对应文件逐字节相同。18 项作者测试全部通过，原独立探针七个试样均跑通。

在冻结项目目录执行以下命令，选择新的输出路径。

```sh
sha256sum -c evidence/v3/source.sha256
python3 -B -m unittest -v
python3 -B reviews/probe_utility_v1.py
python3 -B flow.py examples/fhwa-1624.pdf out-worksheet
python3 -B flow.py examples/reversal.csv out-reversal
python3 -B flow.py examples/shift.csv out-shift
python3 -B flow.py out-worksheet/normalized.csv out-normalized
cmp out-worksheet/ledger.csv out-normalized/ledger.csv
diff -qr evidence/v3/worksheet out-worksheet
diff -qr evidence/v3/reversal out-reversal
diff -qr evidence/v3/shift out-shift
```

本次通过范围为多点杯法原始称量审查、所列公开表单版本的已保存字段、逐行暂缓原因和导出文件。未测试扫描件、纸质原始记录、单点法或现场操作。1 pp 门槛属于本地复核约定；教材页图读数与称量回归仍保留原差额。
