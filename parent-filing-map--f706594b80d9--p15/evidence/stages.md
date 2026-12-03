# 验证记录

## V0：验证两种来源能按角色归并

先解开 Golden Copy 原包，检查 SHA-256 和每份文件头。以 lxml XPath 分别查询直接和最终会计合并记录、对应例外原因；对已列举的十一家机构输出二十二条预期结果。风险是误把基金关系算作母公司或把缺报当作“无母公司”。

运行 `python3 tests/official_oracle.py`。独立于生产解析器的结果为 2 条母公司、12 条例外、8 条缺记录。基金主从与管理人两行均未进入母公司栏。V0 的[原始结果](v0-xpath.json)保留了每一个标识和预期值。V0 遗留问题包括关系过期与登记过期、重叠候选、同一原因的重复记录及跨快照混入。

## V1：离线申报交接表

实现单次顺序扫描的 Python CLI，输出 CSV、结构化 JSON、同批次姓名补充、时间边界和歧义分类。增加原生 XML 证据序号、全部例外原因和引用、多条相同事实的去重汇总、各文件摘要与时间戳。针对 V0 风险添加独立的合成数据及正常入口回归。合成数据的四个角色分别得到 CONFLICT、LAPSED、EXCEPTION、NOT_CURRENT。冲突角色能追溯三个关系记录及一条例外。

```bash
python3 filing_map.py --rr examples/official/GoldenCopy_rr.xml --exceptions examples/official/GoldenCopy_repex.xml --watchlist examples/watchlist.txt --as-of 2021-11-10 --format json
python3 tests/test_filing_map.py
python3 tests/official_oracle.py demo/official-map.json
```

十二项 CLI 回归实际通过；独立 XPath 与交付表逐一比较了 22 行，复核的三个原始成员指纹均匹配。完整输出见 [CLI 测试](v1-tests.txt) 及 [XPath 复验](v1-xpath.json)。示例只验证小型数据语义；没有全世界 LEI 全量基准或独立用户使用研究。未验证完整 XSD，未推断输入日期之外的关系。独立评审状态由批次协调者维护。
