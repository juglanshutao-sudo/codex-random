# P06 独立产品终验

结论为**接受**。2026-12-03 UTC，由初审同一独立评审人 data_review 在 create_batch / 20261202-f706594b80d9 执行。Linux 6.18.64，Python 3.12.14。V1 记录见 [初审](product.md)。本次从统一冻结提交 `06913d1cc43da35828d44ce2e0a2ff973739f9a0` 用 `git archive 提交:项目目录` 提取临时副本，核对项目树 `7bdaf517b20c5ef460213c54f18991a2b258aa42` 后运行。

### P06-1 复验

取 V1 留存的 bad-list.json，包含 `tender.submissionMethod=["electronicSubmission",null]`。再次分别运行 `python rewind.py snapshot bad-list.json --ocid ocds-213czf-000-00002` 与 history。两个命令均退出 2、标准输出 0 字节，stderr 定位到公告和 `/tender/submissionMethod/1 expects string, received null`。原问题已关闭。

### V3 采购期间变动

运行 `python rewind.py diff examples/zambia/*.json --ocid ocds-23g63a01-200502 --from 2018-12-31 --to 2019-01-21 --path /awards`，分别导出 JSON 及 `--format markdown`。两份导出与交付样例逐字节一致。另以 HTMLParser 提取缓存的 OCP 官方 guidance.html 中的 pre JSON，两个输入包均与原始块结构相同，独立发布的 record 中 compiledRelease 也与期末对照件相同。重开结果 10 条净变动，中标金额 13,363.23 → 13,452 ZMW；原纸品的数量被移除，又新增两个不同 ID 的品项。运行 verify_diff.py 对逐字段的期初、期末及公告引用进行回查，check_sources.py 核对 45 个输入文件。

另构造三次公告 r1、r2、r3，将同一估价依次设为 7、11、7，输入按相反次序排列。从第一日至第三日查询 /tender/value/amount，结果 status=unchanged、changes 为空；restored 仍保留 value=7、baseline_sources=[r1]、interval_sources=[r2,r3]。15 项自动测试通过。

**终验接受。** 两个端点的净变化、期间恢复和原始公告都可从报表核实。结论以输入包实际包含的公告为限。[OCP 官方教程](https://standard.open-contracting.org/latest/en/guidance/build/merging/)
