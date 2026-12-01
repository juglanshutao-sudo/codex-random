# Split Journal · 拆分对账簿

一个离线 QIF 导入前核查工具。它帮助记账人回答两件事。一笔工资、报销或混合付款的分摊金额能否还原交易总额？出账中的调拨能否唯一对应到另一本账户的入账？

工资示例包含 7 笔交易。合计 2,500.00 的工资减去税款和储蓄划款，得到净入账 1,908.60。另一次采购少分摊了 0.01。两笔同日 60.00 的信用卡付款同时指向一笔收款。每个金额和备注都可追溯到原文件行号。[实际运行报告](evidence/payday.txt) · [示例账本](examples/payday.qif)

## 运行

使用 Python 3.10 或更新版本，只依赖标准库。在本目录执行以下命令。已在 Linux、CPython 3.12.14 实测。

```sh
python -B journal.py examples/payday.qif
python -B journal.py examples/clean.qif --check
python -B journal.py examples/payday.qif --format json > audit.json
python -B journal.py examples/payday.qif --decisions examples/payday-decisions.json
```

默认返回 0 并打印完整清单。`--check` 在存在拆分差额、未匹配、歧义或暂扣的分录时返回 1。输入格式、导入策略或决定无效时返回 2，并在标准错误流给出诊断，不输出部分报告。单文件或标准输入 `-` 均可使用。单账户文件缺失账户名时指定 `--account Checking`。源文件以只读方式打开，重定向的文件请另取名称。

## 核对与人工消歧

1. 根据 `T<行号>.<分摊序号>` 找到转账分录。交易的 `amount_lines` 指向总金额字段，每个分摊还包含 `category_line`、`amount_lines` 和 `memo_line`。缺少的可选字段标为 null。所有行号从 1 开始。
2. 在同一币种、同一计量单位的账本中，自动匹配要求账户名称互反、金额精确相反、日期在 `--days N` 两侧闭区间内，默认为 3 天。两端都仅有一个候选时配对。金额为零、自转账或父交易拆分不守恒的分录暂扣。已命名账户的自指 Opening Balance 保留在交易清单且略过转账对账。
3. 多个相容对手标为 ambiguous。去查卡片回执或另一份有交易编号的记录。凭据不足时可以原样留待复核。每条展示最多 20 个候选 ID，JSON 中的 `candidate_count` 是全部数量。按账户、对方账户、金额和日期筛选 `transfers` 可看到其余分录。没有候选时标为 unmatched。
4. 用下方命令生成空决定模板。在 `pairs` 中填写两侧的 ID 和具体原因，再运行重放。每条决定必须满足原匹配条件，每一侧最多使用一次。模板绑定原始输入字节的 SHA-256 和全部解析、匹配策略。输入或策略变化后要重新核查。

```sh
python -B journal.py examples/payday.qif --format decisions > decisions-to-review.json
python -B journal.py examples/payday.qif --decisions examples/payday-decisions.json --format json
```

样本决定使用合成回执确认 B 款项。重放后 2 对转账配平，另有 2 条分录未匹配，采购差额仍待查。报告区分有书面依据的 manual 和余下分录中的 reciprocal，保留决定原因。已人工配对的分录从余下候选池中取出，其 candidate_count 为 0，配对关系见 pairs。[决定示例](examples/payday-decisions.json) · [重放后的完整 JSON](evidence/replayed.json)

## 支持的 QIF

- 多账户 `!Account` 区段和 Bank、Cash、CCard、Oth A、Oth L 普通现金账簿。Cat、Class、Payee 列表与 Option/Clear 头不会计入交易。投资登记簿、百分比分摊及未知类型会报错。
- T 和 U 都可作为总额，同时存在时须相等。S/$ 为一个分摊项，E 为该项备注。拆分和含类别的父记录以拆分项为准。无分摊的交易使用父记录的 L；缺失 L 时显示未分类。原样保留科目层级和类别/类标，例如 `Income:Gross/Studio` 与 `[Reserve]/Studio`。
- 金额使用整数分，接受小数点、合法的千分逗号、负号或正号以及至多两位小数。只核对同币种现金账簿。QIF 缺少可靠的币种标记，混合币种、外汇及三位小数不能直接核对。账户名称去除两端空白后，按大小写精确比较。
- ISO 日期始终明确。斜线日期默认月/日/年，日/月/年的账本需指定 `--date-order dmy`。两位年份 00–69 解释为 2000–2069，70–99 解释为 1970–1999，撇号后的短年份解释为 2000 起。对于传统导出的区域小数、不同分隔符或特殊历法，需先明确格式后转换。编码默认 UTF-8（含 BOM），可使用 `--encoding cp1252` 等 Python 支持的文本编码。

## 验证与证据

```sh
python -B -m unittest -v
python -B verify.py
sha256sum -c evidence/final.sha256
```

测试覆盖无类别交易、来源行号、拆分正负号、日期边界、损坏输入、歧义、两侧竞争、人工配对重放及策略变更。验证程序重新生成两份运行产物，与归档文件逐字节比较，再用枚举算法核对随机账本和高碰撞场景。CLI 针对本地账本导出后的核查；它不会修改账本，也不会把推测写入分录。已核读的三个产品、两份需求原文、版本变化及独立复验都可查阅。[需求和参照](SOURCES.md) · [阶段记录](ITERATIONS.md) · [独立审查](reviews/independent.md) · [测试输出](evidence/tests.txt)
