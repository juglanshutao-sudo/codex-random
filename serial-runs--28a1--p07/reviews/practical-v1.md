# 馆际互借台的独立复查 · V1

独立评审人 `/root/fieldreview`，2026-12-03，版本 `9dd47360`。在单独项目副本使用正式 CLI。结论为**规范示例通过，存在会给出错误卷号依据的分支，须修订**。

## 规范与交付

运行 `python3 -B -m unittest -v test_serial_runs`，十项通过。分别运行 `python3 serial_runs.py examples/desk.xml` 及 `--format csv`，六份馆藏记录的两种输出与归档逐字节一致。SCCTP 的教材例为 v.3:no.1(1999:June)。LOC 的已出版规范所列 8–9 未出版、10–11 馆缺、12–14 持有可按指示符和 $w 复算。另核对了第二指示符 2 的 866 精确替代和第二指示符 3 的全局替代。示例是公开规范/教材的转录，未用它推断任何馆的实时可借状态。[LOC 863–865](https://www.loc.gov/marc/holdings/hd863865.html) [教学手册](https://www.loc.gov/aba/pcc/conser/scctp/documents/pdf/Holdings_Instructor-Manual_2009.pdf#page=139)

## 会影响馆员判读的实际输入

- 在同一条 853、同一 $8=1 重复写 `$a v.`、`$a no.`，后跟两条 863，分别是 `$8 1.1 $a 5 $w g` 和 `$8 1.2 $a 10`。CLI 返回 0，并正确将两个端点列为“待核／重复的数值或题名 $a”，同时却肯定显示“馆藏缺口 v.6-9”。重复题名使 `v.` 与 `no.` 无法消歧。建议只有在两端均有可信、唯一编号及题名时生成具体号码。此例仍应保留确有 $w=g 的来源，但以未知卷期/待核交给馆员。
- 一条 866 重复写 `$8 1` 和 `$8 3`，分别有 853 与指示符 2 的 863。V1 报“文字馆藏”并将两组合并。MARC 附录 A 对一条文字声明重复记录多个 $8 的情况，限定这些关联号连续。当前不连续输入应待核，同时保留连续 1、2 的现有能力。[LOC 附录 A](https://www.loc.gov/marc/holdings/echdcntf.html)
- 一条 853 携 `$x 01`，所配 863 携 `$x internal dummy note`，实核 CSV 的两段“字段依据”都丢失了 $x。853 的 $x 表示 calendar change，例如 01 为一月；863 的 $x 才是非公开备注。建议按字段定义区分，保留 853 的出版规律依据并继续过滤 863、866 的内部备注。[LOC 853–855](https://www.loc.gov/marc/holdings/hd853855.html) [LOC 863–865](https://www.loc.gov/marc/holdings/hd863865.html)
- 输入是可解析 XML、仅一条 863 的 `ind2=""` 时，进程退出 1，输出 `IndexError: string index out of range`。README 约定字段问题进入待核，宜将非单字符指示符连同其字段定位列作待核，同时继续处理同集合的其他记录。

程序使用标准输出，重复运行相同记录和格式所得字节一致。README 中的 shell 重定向会按 shell 语义截断用户指定的目标；馆藏单自身没有结果目录发布或无覆盖承诺。
