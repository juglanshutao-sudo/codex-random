# V3 独立产品复验 · Parent Filing Map

评审人 `/root/arts_topics`，日期 2026-12-03 UTC；Debian 13 x86_64、CPython 3.12.14、lxml 6.1.1。运行目录从 `git archive e16f72a85e2d61bf1c548df47f555c4523379f47:parent-filing-map--f706594b80d9--p15` 新建。原 PFM-1、PFM-2 已关闭。跨期审计还有一项复查队列遗漏，PFM-3 待修订。

## 原反例复验

从 `examples/official/GoldenCopy_rr.xml` 开始，每次单独生成 XML。沿用 `examples/watchlist.txt` 和同目录 `GoldenCopy_repex.xml`，实际执行 `python3 -B filing_map.py --rr 变体.xml --exceptions examples/official/GoldenCopy_repex.xml --watchlist examples/watchlist.txt --format json`。

- PFM-1。分别把 RR 第 1 条最终母公司、第 2 条直接母公司的 EndNode 改成该条自己的 StartNode。两次均得到 AMBIGUOUS、空 parent_ids、SELF_PARENT 标记。证据保留被报告的原始 LEI 和各自源序号，另一角色为 REPORTED，整份清单的已覆盖角色均从 14 降到 13。
- PFM-2。相对 RR 快照时间 `2021-11-10T05:21:24Z`，独立测试下表。前三项使用 UTC 表示，第四项同时测试时区与超出 9 位的小数尾零。

| 第一条 RR 的关系期间 | 结果 | 覆盖角色数 |
|---|---|---:|
| 在快照整点开始 | REPORTED | 14 |
| 在整点后 100 纳秒开始 | NOT_CURRENT | 13 |
| 在整点前 1 纳秒结束 | NOT_CURRENT | 13 |
| 开始为 `00:21:24.000000000000-05:00` | REPORTED | 14 |
| 在整点后 0.1 纳秒开始 | 退出 2，错误定位 RelationshipRecord[1] 并提示纳秒边界 | 未生成表 |

## 重新获取来源，分别核算分母

用 Python urllib 从 manifest 指向的两个官方 HTTPS 地址重新下载原 ZIP，分别为 9,198、8,539 字节。重新计算的 SHA-256 分别为 `05f16c919f9a1093cdc3f2f0bb4cf37d341bd57002dbaab06325744f6f58c7a5`、`2d895392557eca300a119c7b4aaa4f28e5f77f90a31bb6423a745f29140901d9`。用 zipfile 读取原始成员，两个时期的 RR、RepEx 和 LEI 共六份与归档内对应文件逐字节相同。[第一期官方样包](https://www.gleif.org/lei-data/access-and-use-lei-data/supporting-documents/2022-01-17_lei-cdf-3.1-and-rr-cdf-2.1-and-repex-cdf-2.1-xml-concatenated-samples_v1.0-final.zip) · [第二期官方样包](https://www.gleif.org/lei-data/access-and-use-lei-data/supporting-documents/2022-02-09_lei-cdf-3.1-and-rr-cdf-2.1-and-repex-cdf-2.1-xml-concatenated-comprehensive-example_v1.0-final.zip)

以 ElementTree 从 LEI 原 XML 读出各期机构号写新清单，独立遍历 RR 和 RepEx，计算每个会计角色有证据的机构号。首期 11 个唯一机构，次期 18 个，互无交集。用下载的两对输入运行 `compare_filings.py`，分别保存 CSV，并以 `csv.DictReader` 从磁盘重新打开。另跑 `--format json`；逐行核对 CSV 的状态、观察码与证据 JSON，使用每个证据序号在各期原生 XML 中查回角色、起点/终点或例外原因，并对照源文件 SHA-256。

| 使用的清单 | 两期各自角色分母 | 共同可比 | 实际结果 |
|---|---|---:|---|
| 将两期的 29 个唯一 LEI 固定用于两期 | 58 / 58 | 58 | 14 和 36 个已覆盖；14 个后期缺、36 个后期初见、8 个两期均缺。 |
| 分别使用两期各自的清单 | 22 / 36 | 0 | 两侧共同覆盖的 percent 均为 JSON null。22 个退出、36 个进入；清单外侧在 JSON 留 null，CSV 写 OUTSIDE_WATCHLIST。 |
| 首期用首期全部，后期改为两份名录各取字典序首项 | 22 / 4 | 2 | 首期独有 20 个角色、后期独有 2 个，只有 2 个可比。 |

固定清单与分期清单的 CSV 各 58 行，分母与首期及次期有申报的数量分别核算。这个数据集是官方格式样本，只能复核这两次输入的申报观察值。

## 同一机构的变化与来源

用 `examples/audit` 的四份原生合成 XML 实跑跨期入口，得到了 REPORTED_PARENT_CHANGED、FILING_TO_EXCEPTION、RELATIONSHIP_TIME_BOUNDARY、NO_EVIDENCE_BOTH。逐行回查两侧 XML，换母有两个不同的确认 LEI，转例外的来源从前期 RR 第 2 条变为后期 RepEx 第 1 条。进一步复制输入、仅移去后期第 1 条 RR、同步 RecordCount，再生成并打开 CSV。该 direct 行变为 EVIDENCE_ABSENT_AFTER；同一机构的 ultimate 仍为 FILING_TO_EXCEPTION，另一机构原第 2 条 RR 的序号已正确变为第 1 条。

重新运行 `python3 -B tests/test_filing_map.py` 和 `python3 -B tests/test_comparison.py`，14 项、9 项分别通过。`python3 -B tests/release_oracle.py` 的输出与归档证据逐字节一致。

## PFM-3 · P2 · 与缺记录相邻的冲突未进入复查队列

负责人为 P15 项目作者，V3 当前开放。README 判读顺序第 2 步说明涉及冲突或待确认的证据送 REVIEW_REQUIRED。共同清单、相同发布范围内，对比四种混合情况均得到了下表结果。

| 前期 | 后期 | 返回的唯一 observation | 汇总的 REVIEW_REQUIRED 条数 |
|---|---|---|---:|
| MISSING | CONFLICT | EVIDENCE_FIRST_OBSERVED | 0 |
| CONFLICT | MISSING | EVIDENCE_ABSENT_AFTER | 0 |
| MISSING | AMBIGUOUS | EVIDENCE_FIRST_OBSERVED | 0 |
| AMBIGUOUS | MISSING | EVIDENCE_ABSENT_AFTER | 0 |

从 `examples/audit` 复现第一行的方法如下。

```sh
python3 - <<'PY'
import copy
from xml.etree import ElementTree as ET
for side in ('before', 'after'):
    tree = ET.parse('examples/audit/' + side + '-rr.xml')
    root = tree.getroot()
    records = root[1]
    if side == 'before':
        records.remove(records[0])
    else:
        second = copy.deepcopy(records[0])
        second.find('.//{*}EndNode/{*}NodeID').text = 'TEST0000000000000366'
        records.append(second)
    root[0].find('{*}RecordCount').text = str(len(records))
    tree.write(side + '-mixed.xml')
PY
python3 -B compare_filings.py --before-rr before-mixed.xml --before-exceptions examples/audit/before-repex.xml --after-rr after-mixed.xml --after-exceptions examples/audit/after-repex.xml --watchlist examples/audit/watchlist.txt --format json
```

机构 TEST0000000000000172 的 direct 后期状态为 CONFLICT，两个候选母公司为 TEST0000000000000366、TEST0000000000000463，均可追到后期 RR 第 1、3 条。通过观察码筛选复查工作的使用者看不到这条矛盾，尽管展开该行后可看到底层状态。验收要求上述四种混合情况可从主要观察或独立复查字段及汇总中一致筛出；普通缺失/初见、名录进出及零分母结果继续正确。文档须给出相同的判读口径。
