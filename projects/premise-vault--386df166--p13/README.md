# Premise Vault · 属性蕴含基

一张档案表里，每份带扫描件且已公开的档案都能全文检索吗？Premise Vault 从表格本身算出足以表达所有必然蕴含的 Duquenne–Guigues 规范基。你可以逐步回放证明，也可以回到原始记录核对反例。命题的有效范围是输入表中的对象。

## 从一张表开始

需要 Python 3.10 或以上，只使用标准库。在本目录运行下列命令。各命令均向标准输出写入 UTF-8 JSON，可以用重定向保存。程序也接受用 `-` 指定标准输入。

```sh
python3 premise_vault.py basis examples/archive.csv
python3 premise_vault.py close examples/archive.csv --given scan --given public
python3 premise_vault.py check examples/archive.csv --given scan --given public --want search
python3 premise_vault.py check examples/archive.csv --given scan --want public
```

示例有六份档案。对 `scan, public`，R1 从空前件推出 `catalogued`，R2 由 `catalogued, scan` 推出 `text`，R4 由 `catalogued, text, public` 推出 `search`。唯一匹配行是 A-01。单凭 `scan` 推出 `public` 则失败，CSV 第 3 条记录 A-02 的 `scan=1, public=0`。[示例 CSV](examples/archive.csv) · [实际运行输出](evidence/demo.json)

## 输入与输出

- 首行是 `object` 和有序的属性列。每个数据单元格必须是 `0` 或 `1`。属性名在属性列中唯一，对象 ID 在行间唯一，两者都须非空、非纯空白。名称逐字匹配，CSV 可使用 UTF-8 BOM、引号和带逗号的名称。多行带引号字段仍算一条 CSV 记录。
- 支持 0–16 个属性。只有表头表示零对象；表头只有 `object` 表示零属性。相同的属性组合可以出现在多个不同对象上。属性若以连字符开头，可用 `--given=-x` 或 `--want=-x`。重复参数逐个指定集合元素，省略全部表示空集。
- `basis` 输出所有属性和规则。规则把伪意图放在 `if`、新推出的属性放在 `then`。编号按前件的整数掩码递增，首个属性为低位。行顺序对规则无影响，属性顺序改变可能导致编号改变。
- `close` 列出闭包、匹配对象和一条确定的规则链。每一步给出触发前后状态和实际增加的属性。一条链可推导闭包内所有属性，步数不保证最短。规则的 `support` 和查询的 `support` 都是满足对应前件的对象数。
- `check` 再给出 `holds`、结论中无法推出的全部属性 `unproved` 和首个反例。反例的 `csv_record` 从表头 1 起算，`present` 是整行取值为 1 的属性，`missing_from_target` 是该行缺失的目标属性。不同反例可能缺失不同目标。
- 没有对象满足前件时，空交集等于属性全集。此时所有结论都成立，`vacuous` 为真，`support` 为零。空结论总是成立。真、假命题都返回退出码 0；错误输入返回退出码 2，诊断写入标准错误。

## 计算约定及验收

集合 P 的双导闭包 P′′ 是所有包含 P 的行的交集。如 P ≠ P′′，且每个严格包含于 P 的伪意图 Q 都满足 Q′′ ⊆ P，P 就是伪意图。按整数掩码递增的 lectic 序枚举意图和伪意图，一遇到伪意图就产生 P → P′′ ∖ P。尝试把一个零位改为一，保留高位前缀并清除低位，再用已知规则求闭包；若高位前缀未改变，该集合就是此位置的最小可能后继。按低位到高位尝试，首先成功者即整序的后继。加入新规则后仍用原候选的位模式寻找后继。新后继必须满足目前全部规则，仍有可能小于原候选被新规则扩张后的闭包。规则链采用前向推理至不动点。规范基对整条规则不可约，删除任意一条会损失至少一个必然结论。

目标用户是愿意打开每条证据自查的形式概念分析学习者。与一般布尔规则求值器相比，这里直接从对象记录构造规范基。验收关心闭包等价、伪意图身份、整条规则不可删及空交集。验证程序用集合和量词遍历三属性的全部 256 种不重复行族，覆盖 16,384 条情境内蕴含判断，并分别删去每条生成的规则。重复行的对象身份以 CLI 独立验证。

```sh
python3 -B -m unittest discover -s tests -v
```

16 属性嵌套档案表仅访问 31 个真子集；11 属性反名义情境中每个子集都是意图，仍须访问 2,047 个真子集。求基时将重复向量合并为一个参与求交的向量，支持数与反例查询仍扫描原始对象。可运行 `python3 -B tests/measure_cli.py` 复测端到端耗时，运行时会随机器负载变化。[测量结果](evidence/v3-timing.txt) · [独立审查](reviews/p14.md)

[理论、实现参照与适用范围](REFERENCES.md) · [阶段记录](ITERATIONS.md) · [核心穷举结果](evidence/v0-oracle.txt)

## 归属与复现

本项目属于批次 `20261202-386df166` 的 P13（G，基础系统）。负责人 `/root/p13`。项目目录 `projects/premise-vault--386df166--p13`。代码、测试和六行教学情境均为本项目编写，运行时使用 Python 标准库。外部资料用于核对理论与工作流，未引入外部源码或数据。
