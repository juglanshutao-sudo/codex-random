# V1 独立产品评审 · Parent Filing Map

评审者为 `/root/arts_topics`，项目负责人负责修订。运行日期为 2026-12-03 UTC，环境为 Debian 13 x86_64、CPython 3.12.14、lxml 6.1.1。冻结提交为 `133fabcaeb2074fb1fc7baf899a19e8770226f30`。使用 `git archive 133fabcaeb2074fb1fc7baf899a19e8770226f30:parent-filing-map--f706594b80d9--p15` 解包到新的临时目录，从该目录运行。以下反例均从独立导出的官方样本修改，属于合成测试输入。

## 实际操作与交接

```sh
python3 -B filing_map.py --rr examples/official/GoldenCopy_rr.xml --exceptions examples/official/GoldenCopy_repex.xml --watchlist examples/watchlist.txt --as-of 2021-11-10
python3 -B tests/test_filing_map.py
python3 -B tests/official_oracle.py demo/official-map.json
```

真实 CLI 输出 22 条角色记录，14 条计入覆盖。两类角色各有 1 条 REPORTED、6 条 EXCEPTION、4 条 MISSING。作者 12 项测试通过，XPath 比对返回 `matched_report=true`。自行构造包含空行、注释、重复大小写机构号的清单，内容依次为小写 `5493007bpzs3lu7j0u61`、其大写写法和 `6354009bjofo62xyix17`。分别运行 CSV 和 JSON 输出并重读。得到四行，源序号依次为 RR 2、RR 1、RepEx 5、RepEx 6。两份输出的证据对象逐行相等，重新散列两份原始输入与 JSON 文件指纹相同。

GLEIF 的 RR-CDF 和 RepEx 定义支持将直接和最终会计合并角色、披露例外分开。官方格式样本有真实来源，README 正确说明覆盖率所指的文件和观察日，未将演示比例推广到全部企业。此前据此推断的离线交接需求与命令行和两种交付格式相符。[RR-CDF](https://www.gleif.org/en/lei-data/access-and-use-lei-data/level-2-data-relationship-record-rr-cdf-2-1-format) · [Reporting Exceptions](https://www.gleif.org/en/lei-data/access-and-use-lei-data/level-2-data-reporting-exceptions-2-1-format) · [格式样本](https://www.gleif.org/en/lei-data/access-and-use-lei-data/supporting-documents)

## PFM-1 · P1 · 自己被确认为自己的最终母公司

状态为开放。官方 RR 的首条是被观察机构的最终母公司。将其 EndNode 改为自身 StartNode，两端 LEI 仍各自通过校验位。保留其他字段和原有的直接母公司记录。

```sh
python3 - <<'PY'
from xml.etree import ElementTree as ET
tree = ET.parse('examples/official/GoldenCopy_rr.xml')
rel = tree.getroot()[1][0]
rel.find('.//{*}EndNode/{*}NodeID').text = rel.findtext('.//{*}StartNode/{*}NodeID')
tree.write('self.xml')
PY
python3 -B filing_map.py --rr self.xml --exceptions examples/official/GoldenCopy_repex.xml --watchlist examples/watchlist.txt --format json
```

实际正常退出；编号 `5493007BPZS3LU7J0U61` 的 ultimate 行为 REPORTED，同一编号出现在 parent_ids。唯一提示为 `RENEWAL_DUE_PASSED`。GLEIF 的 Start Node 规则明确要求起点与终点不同。验收要求要么给出带 RR 条目定位的错误，要么把该条导向待审核、保留原始两端并排除在确认覆盖率之外。若能继续成表，同机构的正常 direct 行应保留。应覆盖两种会计合并角色。[GLEIF State Transition and Validation Rules §3.48](https://www.gleif.org/lei-data/gleif-data-quality-management/downloads/2025-01-23_state-transition-validation-rules_2.8.4.pdf#page=78)

## PFM-2 · P2 · 快照之后 100 纳秒开始的关系被记为当前有效

状态为开放。官方 RR 快照时间为 `2021-11-10T05:21:24Z`。重新读取原始 RR，如下仅修改第一条关系的有效期开始时间，正好落在快照之后 100 纳秒。

```sh
python3 - <<'PY'
from xml.etree import ElementTree as ET
tree = ET.parse('examples/official/GoldenCopy_rr.xml')
tree.getroot()[1][0].find('.//{*}RelationshipPeriod/{*}StartDate').text = '2021-11-10T05:21:24.0000001Z'
tree.write('future.xml')
PY
python3 -B filing_map.py --rr future.xml --exceptions examples/official/GoldenCopy_repex.xml --watchlist examples/watchlist.txt --format json
```

边界对照实际得到如下结果。

| 开始相对快照 | ultimate | 计入覆盖的角色数 |
|---|---|---:|
| 精确相等 | REPORTED | 14 |
| 晚 0.0000001 秒 | REPORTED | 14 |
| 晚 0.000001 秒 | NOT_CURRENT | 13 |

日期解析器允许任意长的小数秒，再用仅保留微秒的 datetime 比较；原始记录却会保留七位小数，与判定冲突。验收要求对非零超额精度作精确判断，或在输入能力边界上明确拒绝。对精确相等、开始稍晚、结束稍早、时区等价四种情况分别复验，确认覆盖数与结果相符。

V1 正常发布样本和两种导出可重现。自指关系与精度问题会实质改变交接表和覆盖率，待负责人修订后复验。
