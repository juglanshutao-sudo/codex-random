# 书目年代取证表

把一批 MARC21 Slim 书目交给编目员复核。选取年代角色、起止年和未知日期策略，得到一份可导入表格软件的角色清单、一份入选记录，以及每条结论所依据的 008 原串。举例说，一册 1983 年再印的 1857 年原作可出现在“原版 1857”的筛选中。只查 1900 年时，这两个时点都不会产生结果。

## 五分钟复跑

使用 Python 3.10 或更新版本，产品只依赖标准库。实测 CPython 3.12.14。把整个项目复制到干净目录后，在项目目录运行下列命令。每次指定一个新输出目录。

```sh
python facets.py examples/shelf.xml --start 1964 --end 1964 --unknown exclude --out run-1964
python facets.py examples/shelf.xml --role original --start 1857 --end 1857 --unknown exclude --out run-original
python -B tests/test_facets.py
```

第一条命令处理 23 条演示记录。四条入选，其中三条为可能命中。明确命中的记录缺少 001，可用输入中的记录序号回溯。第二条命令选中 `loc-r`。要使可能命中仅出现在审计表，传入 `--possible exclude`。要同时交付未知、损坏的候选记录，传入 `--unknown include`。两种政策都不会改变原判。可用角色见 `python facets.py --help`。

| 文件 | 复核方法 |
|---|---|
| `facets.csv` | 输入中每种可解释的角色单列一行。看 `type/date1/date2`、位置、区间端点的上下限和开放状态。各角色都保留，CSV 中的 verdict 是该角色自身相对于查询窗口的判定。 |
| `results.json` | 按输入顺序回查每条记录。看 `record`（从 1 起）、001、全部 008、日期切片、记录级结论及问题。`--role` 作用在这一层。 |
| `selected.json` | 按明确声明的纳入政策交付子集。 |
| `anomalies.json` | 查错长、非法字位、缺失或重复字段、矛盾时间顺序。保留原值。缺少控制号的记录仍可按序号核对。 |
| `summary.json` | 记录输入 SHA-256、查询政策、各类计数。 |

CSV 用 UTF-8。为保留前置零和连续空格，在表格软件中将控制号、Date 1、Date 2 和原串列指定为文本。查看已生成的[示范](demo/README.md)。

## 如何读时间证据

008 统一为 40 个可打印 ASCII 字符，位置从零起算。读取 06、07–10、11–14 时保留空格。展示规范中的井号是示意，XML 中应使用实际空格。角色解释依据 [LOC 008](https://www.loc.gov/marc/bibliographic/bd008a.html)。

| 类型 | 角色 | 语义 |
|---|---|---|
| s / e | single / detailed | 一个编目年份。e 的 Date 2 存月日，支持月末、未知日及只标注月份。 |
| r / t / p | reissue + original / publication + copyright / distribution + production | 两个独立事件。每个事件对查询单独判定。 |
| i / k | collection-inclusive / collection-bulk | 收藏的整体或主体材料跨度。两端同年仍保留收藏角色。命中表示查询窗口穿过编码跨度，个别年份实际有无材料须查目录。 |
| m / c / d / u | multipart-or-execution / serial | 多年分册或制作时段、连续出版时段。c、m 的末尾 9999 是开放；u 的 uuuu 表示结束情况未知。 |
| q | uncertain-single | 一个事件可能发生在两年之间。只覆盖其中一部分的查询为 possible。 |
| n / b / 竖线 | unassigned | 未知日期、含公元前日期或类型未编码。读出原因，公元前详细日期可另查 046。 |

`hit` 表示在所有与编码相容的解释下，所选角色的事件或跨度都与查询相交。`possible` 表示仅部分解释相交，`miss` 表示可以排除，`unknown` 表示缺少可判定的证据，`not-applicable` 表示记录另有明确角色。开放记录的起始年可证，起始之后某个年份如果没有末年证据，结果为 possible。s 中确切的四个数字也可能代表编目推定年。原例的文字著录应与 008 一同阅读。

单一事件允许部分数字为 u，如 `19u5` 只候选末位为 5 的年份。跨度端点在“始年不晚于终年”的约束下收紧。q 的端点给出一次事件的可能范围。未知与填充的原码保留在证据列。损坏的 008 整体隔离；若仅标识字段异常，仍保留可解释的日期。查询采用 1–9999 的公元年闭区间。遇到 9999 的日期字段仅接受 c/m 的结尾编码。

## 需求、标准与验收

受众是核查检索年代面或编制档案专题书目的编目员。明尼苏达历史学会的实务要求单年度收藏仍以 i 重复写入两个年份。该馆的馆藏编目流程、角色及日期写法有公开依据；逐条目测或用表格平铺两列作为本项目比较基线，是工作情境推断。可观察的改进是同一份导出里能同时查看编码、政策和异常，并按“原版”与“再版”分别查询。没有机构实测节省工时的数据。[参照阅读与差距](evidence/references.md)

成功条件、失败例与高水平目标见[预登记](evidence/acceptance.md)。V0 在真实记录上检查固定位置，用反例区分三个日期模型。V1 在主入口运行真实数据，并用同一源文件重复检查三个年份及错误路径。[阶段记录](evidence/stages.md)

## 数据与限制

`examples/shelf.xml` 为本项目编写的精简合成书目，`loc-` 行仅按 LOC 实例转写日期，其他字段和记录号为演示自造。完整真实测试输入可用下列步骤按固定提交下载。产品演示和单元测试可离线运行，只有重建完整第三方样本及安装独立解析器需要联网。

```sh
python scripts/get_sample.py batch.xml
python facets.py batch.xml --start 1957 --end 1957 --unknown exclude --out real-1957
python -m venv .oracle
.oracle/bin/python -m pip install pymarc==5.4.1
.oracle/bin/python scripts/verify_real.py batch.xml
```

数据来源和固定摘要见[上游清单](examples/upstream.json)。工具读取 MARC21 Slim 命名空间中的书目 record 或 collection，整体解析输入并在内存中保存审计数据，适用于内存可容纳的批次。多个输入文件分别查询。范围只涵盖现代 008 的年代编码，不校验完整书目模式，也不解析 046、公历前年份、260/264 文字中的大约年和馆藏说明来纠正编码。跨记录标识碰撞依输入序号区分。已存在输出目录会触发错误。原创代码、合成示例及文档使用 [MIT 许可](LICENSE)，上游原始文献和测试数据遵循各自来源条件。

## 用一个年份复核可能命中

```sh
python facets.py examples/calendar.xml --start 1972 --end 1972 --unknown exclude --out calendar-1972
python -B -m unittest discover -s tests -v
```

在 [1972 年样例](demo/calendar/facets.csv) 中，`e19uu0229` 有 24 个相容年。CSV 给出窗口内的 1972 和窗口外的 1904，二者都能组成合法的 2 月 29 日。如果只查 1971，窗口内见证为空，判定为 miss。年月日校验使用向前推算的公历；早期编目的原历法需要另行核对。

`overlap_example` 是能使命中成立的一个解释，`disjoint_example` 是能使排除成立的一个解释。两列都有值就能核查 possible 的两个方向。点和 q 的值为单个年份，`compatible_year_count` 表示可选事件年的总数。跨度的示例如 `1970..1978`，表示一种与原编码相容的起止年推演。开放或未知终点的示例年份仅用于证明判定。两个见证均空时该角色证据不足。

[当前版本独立复验、冻结源码与初审记录](reviews/DELIVERY.md)
