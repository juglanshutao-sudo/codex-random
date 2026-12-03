# P06 测站资格簿 · 产品终验

**结论：支持按完整本地快照、显式窗口和固定节律验收 V3。** V1 末页产生 20 个伪缺槽，以及空报表无法独立重算的两项问题均已关闭。

独立产品评审 `/root/field_review`，归属 `/root`，未参与实现。2026-12-03 核对、单独归档 V2 提交 `0d45fed3592596dc16f350e2be91f03f3d45c013`、项目树 `1bbd51029e36213199f9f41558e5f5d5c4bfeac8` 和 V3 提交 `045fb192bc4e219934c97d6018d4c886a4eb84e2`、树 `133cc356d9293c2b1c5cdbb0f137f2644f1e0bff`。系统为 Linux，Python 3.12.14 和系统 IANA 时区。V2/V3 分别运行初验探针；在 V3 运行 `python tools/verify.py`、`python tools/check_scope.py`、`python tools/verify_v3.py 新目录` 和 `python /path/to/product/final-probe.py 新目录`。检查了分页、来源范围、节律锚点、收据与重放实现。

- **末页识别。** 保留一个实际观测，同时附上 numberMatched=21、numberReturned=1 和 prev 链接。两版的 coverage 与 diff 均退出 2，不输出任何缺槽或删除。全部 21 项的真实五小时窗口仍得到 21/21；对已标记为合成的变体比较仍有 8 条不同类型的修订。
- **带来源的交付。** 真实爱达荷次日文件有 6 条，UTC 从 08:15 起每 4 小时一次。按前一日同相位的锚点复算，并改以 Provisional 过滤，得到 present=6、qualifying=0、excluded_by_filter=6、missing=0。把 gaps 和回执单独保存，关闭后核对源和 CSV 两个 SHA-256，改名后的源能重放 0 行数据、仅含表头的原 CSV，哈希为 `1cf6e9af65e167af5a323aac6d213203ea8490d6f0318041d5c437cab40bf415`。向源文件增加一个换行后退出 2，拒绝重放。V3 也成功重开冻结 V2 的 complete.receipt.json。
- **换时与预期序列。** 重跑官方样本与职能边界，春季 92 槽、秋季 100 槽；Lord Howe 半小时回拨测试有 98 槽、2 个 fold=1。连续 7 分钟锚点跨午夜依次为 23:59、00:06、00:13，明确指定但空交付的六个机会仍记为 missing。两天的实样只能支持这次四小时节律核查。

USGS 官方接口和 schema 支持即时读数、资格、刷新时间及原始文本审计。该工具依据实际查询的时间和筛选条件限制缺失结论，OGC 的总数、分页链接和游标提供了可检查的不完整性线索。若无这些线索和可信清单，任意截断文件的完整性依然不可从文件自身证明。IANA fold 处理经真实换时数据验证；一次工作单仍需一个已知固定节律和时区，文件缺槽无法证明测站停机。[USGS 集合](https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous?f=json) · [USGS schema](https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous/schema?f=json) · [OGC](https://docs.ogc.org/is/17-069r4/17-069r4.html) · [ZoneInfo](https://docs.python.org/3/library/zoneinfo.html)

[初验](product.md) · [V2 回放](product/v2-regression.txt) · [V3 回放](product/v3-regression.txt) · [复核探针](product/final-probe.py) · [实际输出](product/v3-boundaries.txt)
