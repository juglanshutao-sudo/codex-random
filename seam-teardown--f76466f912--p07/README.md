# 卷边拆检簿 · Seam Teardown

> V4 已通过独立终验。[评审与版本](../_lab/batches/20261202-f76466f912/reviews/P07/README.md) · [批次运行记录](../_lab/batches/20261202-f76466f912/clean-run/README.md) · [同批作品与启动命令](../_lab/batches/20261202-f76466f912/README.md)

封罐质控记录员可以为两个封罐头分别开具圆罐拆检工作单。程序按每只罐、每个标记方位追溯仪器原始读数，列出缺测、方法误填、重复读数与超出指定规格的项目。使用 Python 3.10 以上版本，全部依赖来自标准库。

## 跑一份工作单

在本项目目录执行。示例读数、规格、动作与签名代号全部为教学自拟值。

```sh
python -B seam.py inspect examples/plan.json examples/complete.csv
python -B seam.py template examples/plan.json > blank.csv
python -B seam.py inspect examples/flags-plan.json examples/flags.csv --export investigation.zip
python -B -m unittest -v
```

第三条会写出工作单并以 1 退出。0 表示本单声明的字段与限制均通过自动检查，1 表示可读工作单有待复核项，2 表示输入格式或文件操作错误。导出目标须为新文件，可留存多个检查版本。已生成的完整示例见 [sample.zip](evidence/sample.zip)，错填样例的逐行诊断见 [flags.txt](evidence/flags.txt)。

## 从现场记录到复核

1. 复制 `examples/plan.json`。同一计划对应同一批次、产品、盖型、供应商规格版本与盖材厚度。按现场文件录入阈值、单位、盖厚及其证书号。每个样品有唯一罐号、封罐头、时间（含时区）、操作人及方法。每个计划角度均以现场标出的基准为原点。千分尺工作单使用三处相隔 120° 的名义标记，光学工作单至少两处不同标记。这里的整数角度是测点标识，实际分切位置和与接缝的距离须由现场核对。
2. 使用 `template` 生成逐点 CSV。在相应行填读数、单位及仪器号或观察人，保留原始数位。长度允许 mm、in、mil（千分之一英寸），无皱紧密度按百分比填。千分尺需罐身钩、盖钩、卷边宽、卷边厚、紧密度。光学需罐身钩、截面实际搭接、厚度、人工紧密度。厚度可来自千分尺或光学设备，紧密度需人工拆开观察。班组可在视觉检查后补填 `visual`，在 `action` 记后续处理。标记仅证明填单人声明的位置，程序无法由数字区分两张图是否拍自同一实际切口。
3. 运行 `inspect`。每点显示可用字段数。相同位置同字段的重复行全部待核，空值或不符来源的记录无法参与计算。单位可解析仍可能录错，局部规格越界会保留原数、换算结果和行号。核实原始纸单后，可另存修订版再生成新归档。修改示例规格时，`limits` 的每个区间可给 min、max 或两者，端点包含在内。未配置阈值的字段只核查完整性和输入合法性。
4. `--export` 输出 ZIP。里面有原计划、CSV 原字节、输入 SHA-256、逐点表、原值和归一值明细、问题清单、文本工作单、完整 JSON。二次分析用 report.json，保管输入用 original.csv。

## 计算口径

计算搭接为同点罐身钩 + 同点盖钩 + 此盖型盖材厚度 − 同点卷边宽，各量先转换成 mm。首个训练测点为 (0.079 + 0.077 + 0.010 − 0.115) in = 1.2954 mm。光学栏保留该截面的直接测量来源。样例 B01 的 45° 为 1.14 mm。程序使用 FDA 指南列出的未修正计算式。供应商规格必须对应同一口径，CFIA 所举特定厂区分段修正值需要另外处理。现场授权人员负责判断外观与处理措施，工单仅整理指定计划中的证据。

## 阶段

- V0 检查单位、长度链和两种来源的隔离。运行 `python -B evidence/v0_spike.py`，保留了 [原始输出](evidence/v0.txt)。尖峰只有单点，无法追查输入行、同字段重复和整罐方位。
- V1 加入计划、录入模板、规格限值、逐点验证、人工外观及原件导出。23 项读数覆盖 2 只罐，V1 的 7 项回归均已执行。[测试记录](evidence/v1-tests.txt)
- V2 修复独立评审发现的光学零搭接问题。运行 `python -B seam.py inspect examples/plan.json examples/observed-zero.csv`，H2/B01/45 的第 18 行保留实测 0 mm，低于教学规格 1.0 mm，产生 LIMIT。空读数和缺行产生 MISSING，负长度和错误单位产生 INVALID。[修正前复现](evidence/v1-reproduced-zero.txt) · [V2 工作单](evidence/v2-zero.txt) · [V2 测试](evidence/v2-tests.txt)
- V3 的逐罐汇总遍历已验证的逐点结果，分别报告本罐的最小计算搭接或最小光学搭接。表中同时显示搭接已记录数、整点全部字段齐全数和外观填写状态。若某处缺测，仍展示已记录值的最小值，标记 partial；全部缺测则留空并标记 missing。所有并列最小点都保留角度、来源行与仪器号。计算值还保留使用的盖板证书。这里的“完整”只指记录覆盖，即使所有点已记录也可能越限。[完整案例](evidence/complete.txt) · [零值导出](evidence/observed-zero.zip) · [12 项回归](evidence/v3-tests.txt)
- 报表与 ZIP 中的 `sample_minima.csv`、`report.json` 列出同一汇总。可按第一条 inspect 命令重算。对已有切口的物理身份和测量真实性仍须现场复核。项目承诺和资料见 [立项约定](CHARTER.md)。
- V4 修复独立复验发现的负数导出差异。运行 `python -B seam.py inspect examples/plan.json examples/negative-overlap.csv --export negative.zip`。A01/60° 的罐身钩 2 mm、盖钩 80 mil、盖厚 0.010 in 和宽度 0.2 in 算得 −0.794 mm，几何与规格均提示复核。ZIP 中两个计算结果 CSV 均可用 Decimal 直接读取有符号数。仪器标识等原始文本在派生 CSV 内保留电子表格文本保护，输入原字节存于 original.csv。跨格式回归同时检查文本工作单、JSON、逐点及逐罐 CSV 和原始读数表。[可重开的示例归档](evidence/negative-overlap.zip) · [13 项回归](evidence/v4-tests.txt)
