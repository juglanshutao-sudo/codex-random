# P06 最终版本独立复验

评审人为 `/root/accept_gedcom`，项目负责人为 `/root/p06`。本次从提交 `8c1f09802416cf743e844a66bb48fe444efce5ee` 单独解包 `gedcom-kin--b7f31--p06`，项目树为 `64726dd2eb3c575b8e11feb5807bcef4ee1f7fc2`。使用 Linux、Python 3.12.14。

按 README 执行 `python3 -B -m unittest discover -s tests -v`，11 项通过，覆盖深层图、歧义编号、单向引用、事件层级等。执行 `python3 -B kin.py examples/mill-reconciled.ged`，得到 3 人、2 个家庭、4 组双向成员关系、0 项发现，退出码 0。

自建 GEDCOM 7 样本检查同一人物与家庭之间两条 FAMC 声明强度不同的情况。初始输入如下。

```text
0 HEAD
1 GEDC
2 VERS 7.0
0 @A@ INDI
1 FAMC @FA@
2 STAT DISPROVEN
1 FAMS @FB@
0 @B@ INDI
1 FAMC @FB@
1 FAMS @FA@
0 @FA@ FAM
1 HUSB @B@
1 CHIL @A@
0 @FB@ FAM
1 HUSB @A@
1 CHIL @B@
0 TRLR
```

执行 `python3 -B kin.py - --json <boundary.ged`。退出码为 1；2 人、2 个家庭、4 组双向关系，唯一发现为四跳环，依据为 `reciprocal-qualified`。在第 6 行之后增加不带限定的 `1 FAMC @FA@` 并再次运行，退出码、关系数和闭合路径相同。依据变为 `reciprocal-uncontested`，该跳同时保留第 5 行和第 7 行的声明、第 6 行的 DISPROVEN 及家庭一侧第 14 行的证据。两次报告均能逐行对应输入，符合 README 关于重复声明及环证据的定义。复验通过。
