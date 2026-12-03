# 图书发行地域声明核对

供出版社的发行编辑在向渠道提交 ONIX 前核对地域声明。选择要审阅的国家，逐项查看每个产品的排他授权、非排他授权、明确不可售、冲突、重叠和遗漏。输出可追溯至原文件、RecordReference、产品顺序及声明序号。

## 打开示例

下载项目后用浏览器打开 `report.html`，选择加拿大，展开 CA-OVERLAP。第一条声明借 WORLD 纳入加拿大，第二条又把加拿大列为非排他授权。切换新西兰，CA-OVERLAP 只剩第一条命中。这个报告可直接离线打开。

用 Python 3.10+（标准库）查看七份样例的完整审阅报告：

```sh
python3 rights.py demo --out demo-report
```

打开生成的 `demo-report/review.html`。可按国家、结论和产品过滤，展开每行检查命中及跳过的声明。

## 核对自己的文件

```sh
python3 rights.py audit catalogue.xml next-feed.xml --countries CA,US,GB,DE --out review
python3 -m unittest discover -s tests -v
```

`--countries` 支持逗号或空格分隔（带空格时用引号），保留输入顺序并去重。输入为 ONIX 3.0 或 3.1 参考长标签 XML，支持官方命名空间和无命名空间消息。每个文件可以有多个产品；同名 RecordReference 保留各自文件和产品序号。

| 产物 | 用途 |
| --- | --- |
| `markets.csv` | 按产品与国家筛选、交付；含逐条声明号、原始类别、匹配范围及理由 |
| `audit.json` | 逐行保留原始国家和地域词元、命中状态、限制位置以及 ROW 使用情况 |
| `review.html` | 离线单文件报告，可筛选后逐行打开证据 |

命令成功退出 0，包括发现冲突的情况。无法读取或解析输入、国家码错误及输出错误退出 2。全部输入解析完成后才写报告，可再次运行刷新同名产物。CSV 对可能被表格应用解释为公式的标识加前置单引号，JSON 中保留原值。

## 如何阅读结论

| 状态 | 编辑如何处理 |
| --- | --- |
| exclusive / non_exclusive | 类别 01 / 02；检查已纳入的国家和排除范围 |
| not_for_sale | 原始 03–06 明示该产品不可售；详见命中声明，04–06 保留具体原因 |
| conflict | 同国声明的销售或权利类别不相容；查看所有命中项，修订矛盾类别 |
| overlap | 多个相容声明命中同国；按互斥原则调整适用范围 |
| missing | 未覆盖且无 ROW，或 ROW 值为 00；向权利资料维护人补问 |
| review | 范围、特殊销售限制或原始类别需要人工解释；JSON 保留问题所在字段 |

国家列表和 WORLD 构成纳入范围，再减去排除国家。只有所有显式声明均可确定未覆盖某国时，才对该国读取 ROW。子国家地区和未支持的地域组保留原值；例如 US-AK 只能影响美国的全国结论。两个确定命中的不相容声明始终保留冲突，即使另外还有待核声明。相同声明以及 03 与具体不可售理由的组合标为重叠，04、05、06 之间不同的持权理由标为冲突。

审阅对象为 PublishingDetail 中出版社声明的销售权利。价格、渠道报价、库存、合同、履行能力及其他 ProductSupply 数据超出核对范围。报告按整国汇总，暂未展开国际地域组、各国行政区、时段或渠道限制。本工具只读取所需的 ONIX 字段，未执行完整 XSD 校验。

[夹具依据与验收记录](docs/validation.md)

## 需处理的记录

“处理范围”可以只看需处理的记录，也可专查缺 RecordReference 的行。缺号时，文件名与 Product[n] 可定位到原 XML。权利结论仍按该国的命中声明给出。CSV 与 JSON 提供 needs_action、action_reasons 和中文 explanation。

## 混合目录复核

`report.html` 内置五个产品、两个国家。选择“需处理”可按顺序检查七条记录。用“上一条待处理／下一条待处理”跳至并展开证据；键盘支持 Tab、Enter 和 Alt+↑/↓。筛选“RecordReference 重号”后，可从一份文件跳到同一编号的另一份产品。重复标识按本次输入范围提示，编辑可据文件、发送方及版本判断是否需要改号。每个产品的所有审阅国家保留同一标识提示。

```sh
python3 rights.py audit examples/03-conflict.xml examples/mixed/atlantic.xml examples/mixed/pacific.xml --countries CA,NZ --out mixed-report
```

可在源 XML 补上缺号、核实重号的来源并修正互相冲突的地域，再运行相同命令。CSV 的 `reference_occurrences` 列为 JSON 数组，可按文件及 Product 序号回到每个同号来源。
