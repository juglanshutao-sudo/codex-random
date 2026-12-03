# 电台通联方格成绩单

为一个本台地点和地面波段整理 VUCC 备查表。每格保留首联、首个有逐格证据的通联，以及能回查整段历史的原始记录号。输入文件留在本机。使用 Python 3.10 或以上的标准库。

## 从一张纸卡开始

在本目录运行以下命令，选择已列出的地点和波段。准备两个尚不存在的输出目录。

```sh
python -B run.py list examples/field-day.adi
python -B run.py report examples/field-day.adi --at DEMO0@FN31PR --band 2m --out first-report
python -B run.py report examples/field-day.adi --at DEMO0@FN31PR --band 2m --cards examples/cards-checked.csv --out checked-report
```

第一次运行得到 7 个已联络方格，均待确认。打开 first-report/paper-template.csv，查看对应纸卡，在能逐格支持的行将 checked 填为 Y，另存为 UTF-8 CSV。第三条命令中的 `--cards` 指向编辑后的文件即可重算。演练用的 examples/cards-checked.csv 已核对三格。第 3 条记录位于四角，仅 EM97、FM07 有纸卡支持。FN42 首联为记录 1，而纸卡来自记录 2。原始文件字节一旦改变，旧核对表将被拒绝，防止记录号错位。[演练格表](evidence/demo/grids.csv) · [逐条通联](evidence/demo/evidence.csv) · [待补记录](evidence/demo/review.csv)

也可以单独导入 LoTW 原格式报告。本例由项目模拟报告格式，用于检查标志含义和跨换日线两格。实际 LoTW 下载时选取本台呼号、本台地点与对方地点详情。记录的 PROGRAMID、纸卡核对结果和地点均由文件作者或操作者自述。

```sh
python -B run.py report examples/lotw-format.adi --at DEMO0@FN31PR --band 2m --out lotw-report
python -B verify.py
```


## 用自己的 LoTW 报告核查日志

从 LoTW 下载含本台和对台地点详情的 ADI，随本地日志一起交给 `--lotw`。对照使用完全相同的本台呼号、完整本台定位符、波段、对台呼号、UTC、模式与子模式。四位时间补零秒，其他秒差保持未匹配。完整键只在每一边各出现一次、报告 QSL_RCVD=Y、两条记录均满足地面条件时，才把相同的四位方格列为有证据。某些真实 LoTW 确认会因日志的模式转换或时间差留待人工核对。

```sh
python -B run.py report examples/field-day.adi --at DEMO0@FN31PR --band 2m --cards examples/cards-checked.csv --lotw examples/field-day-lotw.adi --out joined-report
python -B research/station_check.py
python -B research/crosscheck.py
```

同一日志的已联络格保持 7 个，有证据的格由纸卡的 3 个增为 6 个。reconciliation.csv 可同时查到本地与报告原始记录号、两边申报的格和实际有证据的交集。例中本地记录 3 填四个格，报告记录 2 填两个格，新增的 LoTW 证据只落在 EM98 和 FM08。FN41 的报告有两个候选记录，留作人工区分。grids.csv 的 proof_qso 是本地代表，proof_report_qso 可回查对照档。summary.txt 保存两个源档的 SHA-256，便于复查同一版本。[双档格表](evidence/reconciled/grids.csv) · [逐条对账](evidence/reconciled/reconciliation.csv)

这两份日志用完全相同的本台地点标识。标准本台字段缺失时采用 APP_LOTW_OWNCALL。两种本台字段同时出现且不同，或任一端的实际呼号以 /AM 结尾，都会进入待补或排除；常见 /MM 仍参与地面规则检查。程序依据文件自述来源作核查。使用者应保留原始下载档、实物卡和实际架台地点记录。

## 处理自己的文件

1. 从日志软件导出 ASCII ADI，运行 `python -B run.py list radio.adi`。本台身份取 STATION_CALLSIGN、地点取 MY_GRIDSQUARE 或 MY_VUCC_GRIDS。对台需要 CALL、日期 QSO_DATE、开始时间 TIME_ON、MODE，以及 GRIDSQUARE 或 VUCC_GRIDS。波段读取 BAND，也可由 FREQ 的 MHz 推导。若大量记录缺地点，使用 `list radio.adi --issues missing.csv` 保存全部定位/波段问题。
2. 从列表复制完整的 `呼号@地点` 和波段代入 report。先核对记录属于同一实际架台位置。相同四位格可能覆盖多个架台点，不同精度的本台格分别列出。地点清单显示初始条数，地面检查在生成工作表时执行。
3. 在 grids.csv 按 status 筛选待确认，或按 grid 排序逐卡核对。records 为该格关联的原始日志记录数，复联会增加此数。首联和确认代表比较通联 UTC，平手按原始顺序。若不同时间收到卡，代表仍取已核实记录中通联最早的一条。
4. 在 evidence.csv 按方格找原始记录号、呼号、UTC、模式、原始 QSL 标记与处理原因。review.csv 列出参与选择但缺资料或已明确排除的记录，summary.txt 记录输入 SHA-256、过滤计数。每份纸卡模板保留同一指纹，已勾选行还校验记录号、格号、对台呼号和通联时间。

## 确认证据和范围

- 普通 ADI 的 QSL_RCVD=Y 或旧值 V 表示可核对收卡。按卡片上的格号逐行勾选才构成纸卡证据。仅有 LOTW_QSL_RCVD 标记时可回到 LoTW 核对对台的签名地点。eQSL 或纯电子传递不作为人工纸卡依据。
- PROGRAMID=LoTW 的原格式报告中，QSL_RCVD=Y 且存在有效对台格时列为 LoTW 格证据。普通日志还可附一份原格式报告作逐格对账。正式确认以原卡、LoTW 和 ARRL 的审定为准。
- 对台格可为 4、6 或 8 位，按前四位归并。VUCC_GRIDS 只允许两个共边格或四个交点格。经度在国际换日线处首尾相连，纬度不能跨极点。物理同处两格或四格的事实需由原始证明核对。
- 支持 6m、2m、1.25m、70cm 至 submm 的规则表中地面波段，具体列表见 `report --help`。已明确的卫星、中继、互联网辅助、跨段、航空移动、SWL、未完成、早于 1983 年等记录排入核查表。日志没有写明的中继或地点距离无法自行判定。[ARRL 规则](https://www.arrl.org/files/file/Awards/VUCC_Rules.pdf)
- 解析 ADI ASCII 字段长度、可选文件头、混合大小写、字段值中的标签文字、LoTW 尾标志。ADX XML 需先转为 ADI。损坏字段或重复字段导致退出码 2。每次报告写入新目录，现有报告保留。

## 复现材料

[V0 目标与验收](research/intent.md) · [官方整档验证结果](evidence/v0.txt) · [实际 CLI 导入](evidence/official-import.txt) · [V1 回归结果](evidence/v1.txt) · [独立评审原例](reviews/design-v1.md) · [V2 航空与身份复验](evidence/v2.md) · [V3 对账实测](evidence/v3.txt) · [来源、样本许可与官方数据复验](research/references.md)。练习日志与核对表为原创虚构数据，按 CC0 1.0 提供。
