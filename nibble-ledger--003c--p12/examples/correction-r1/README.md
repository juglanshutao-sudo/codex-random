# 把 R03 的贷项从 −178.45 更正为 −187.45

四笔模拟账目中，R03 的贷项通知单约定每件贷记 1.50，共 125 件，另扣 0.05。应贷金额为 `125 × 1.50 − 0.05 = 187.45`，以负号记入账本。原记录误记为 `-178.45`。交付更正文件时，需要证明金额已改对、其余三笔和所有非金额字节均可保真回写。

本例的通知单、原始金额和四条 12 字节记录都是为此案例手工指定的模拟输入。数据使用项目的[现有布局](../layout.json)。下面的空格分出客户标记、金额、不解释的两字节、件数和末字节，可与 48 字节的 [before.bin](before.bin) 对照。客户标记在这个样本中是 ASCII。

| 标记 | 原记录 hex | 原金额 | 件数 |
|---|---|---:|---:|
| R01 | `523031 03780A D101 00020F FE` | 37.80 | 20 |
| R02 | `523032 00000D D102 00000F FC` | −0.00 | 0 |
| R03 | `523033 17845B CAFE 00125F 80` | −178.45 | 125 |
| R04 | `523034 03117E 11FE 00007F 7F` | 31.17 | 7 |

## 重放与手工复核

在 Nibble Ledger 项目根目录执行以下命令。需要 Python 3.8+ 标准库，以及可写的新目录。每次重放指定一个全新的子目录，以便发现缺失的输出或不小心沿用的旧结果。

```sh
case_dir=examples/correction-r1
work=$(mktemp -d)
python3 -B "$case_dir/replay.py" "$work/r03"
cat "$work/r03/decoded.csv"
cat "$work/r03/reopened.csv"
```

单元格编辑发生在第 3 笔的 `amount` 列。[corrected.csv](corrected.csv) 是普通 CLI 导出后编辑的 UTF-8 CSV。该行的 `record_hex` 提供原始记录供编码器保留填充和 B 符号。重开后它才显示新的物理字节。

```diff
-3,52303317845BCAFE00125F80,-178.45,125
+3,52303317845BCAFE00125F80,-187.45,125
```

也可以直接把这份改过一个单元格的表写出并读回，逐字节对比随附的 [after.bin](after.bin)。

```sh
python3 -B ledger.py encode examples/layout.json "$case_dir/corrected.csv" "$work/manual.bin"
cmp "$case_dir/after.bin" "$work/manual.bin"
python3 -B ledger.py decode examples/layout.json "$work/manual.bin" "$work/manual.csv"
cat "$work/manual.csv"
```

## 对账与失败恢复

| 核对项 | 实测结果 |
|---|---|
| 文件长度、绝对字节差异（0 起算） | 更正前后均为 48 字节。偏移 27 的 `17 → 18`，偏移 28 的 `84 → 74`。其余 46 字节完全相同。 |
| R03 金额和符号 | 金额占偏移 27–29，从 `17 84 5B` 变为 `18 74 5B`。同号改写保留末半字节 B。四笔金额符号仍依次为 A、D、B、E；件数均保留 F。 |
| 重开后的控制总数 | 四笔金额合计从 −109.48 变为 −118.48，差额 −9.00，件数仍为 152。第二笔仍读为 `-0.00`。 |
| 已有目标的失败重试 | 在另一个 CSV 中先把 R01 的合法金额改为 38.80，再把 R04 改为超出两位精度的 31.171，目标仍是刚写出的 `after.bin`。编码器在第 4 笔的 `amount` 返回 2。逐字节比较确认完整目标仍是上一次成功的版本，R01 的试写也未生效。 |

[replay.py](replay.py) 通过子进程执行 `decode → encode → decode`，随后单独发起预期失败的 `encode`。它以手写十六进制输入、固定长度和预期偏移校验实际文件，逐条核对 CSV 的记录号、数值、件数、原始 hex，再用标准库 `Decimal` 计算合计。校验过程独立于项目的字段编码逻辑。2026-12-04 的实际重放输出存于 [receipt.txt](receipt.txt)。另以五个内存中的变体复核差异检查，分别篡改 R03 的不透明字节、将 B 换为 D、将负零 D 换为 C、截短及追加一字节，五个变体均被拒绝。

| 文件 | SHA-256 |
|---|---|
| `before.bin` | `6aefaea02aecda281013ec7c341adfa9094e347a9f73cd3f0496fdb6b4508639` |
| `corrected.csv` | `a38ca0c2f4244be048556bed11cb28014a75376ee1bd0c0e4d6e5df7d7473714` |
| `after.bin` | `234f1ec7585c644951cb57945ab13c90a7abbaaa8f1492725a5b8b2293293da3` |
