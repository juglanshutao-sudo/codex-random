# 夹具依据与验收

七个 XML 是为地域判定缩小的产品摘录。RecordReference 为本项目自设的索引。它们仅用于重现本工具处理的 P.21 销售权字段。下表按字段和业务规则给出来源。

| 文件 | 对照与预期 |
| --- | --- |
| 01-world-minus-ca.xml | WORLD 排他、排除 CA。US 命中 01；CA 没有 ROW，结论为信息不全。 |
| 02-explicit-ca.xml | 给 01 添加覆盖 CA 的独立 02。CA 命中第二条；其他给定国家仍命中第一条。 |
| 03-conflict.xml | 取消排除后，WORLD 01 和 CA 02 同时命中加拿大，双方来源均可展开。 |
| 04-kobo-row.xml | 采用 Kobo 长标签示例的类别及国家组 US/CA/BR=01、ROW=03。DE 明确不可售。 |
| 05-region.xml | 采用 EDItEUR 3.0 规范的美国示例，US 排除 US-AK / US-HI，ROW=03。全国 US 待核，CA 命中 ROW。 |
| 06-overlap.xml | 两条 01 同时覆盖加拿大；同一类型的重复不被覆盖或静默去重。 |
| 07-restriction.xml | 英国和爱尔兰的 01 附带渠道限制。GB 标为待核；CA 的 ROW=00 表示未知。 |

BookNet Canada 说明同一产品在同一地域的声明须互斥，列举同时把加拿大列为排他和非排他的问题。01–03 与 06 是据此构造的边界情况。[BookNet Canada](https://booknetcanada.ca/blog/2015/8/17/onix-21-to-30-sales-rights/)

Kobo 的长标签示例列出显式国家和 ROW。04 复用其字段值；这是公开示例，不代表某本真实图书的合同。[Kobo Content Operations](https://kobocontentoperations.zendesk.com/hc/en-us/articles/23350305230875-Sales-Rights)

EDItEUR 格式规范 P.21 的美国例子演示整国减部分州和剩余地域。本工具保留州码并要求编辑核对。类别 00 只用于 ROW，03–06 均属不可售，但所持权利及原因不同。07、08 带特别限制，工具保留原码供复核。[EDItEUR ONIX 3.0 规范镜像](https://www.hanmoto.com/pub/onix/ONIX_for_Books_Format_Specification_3.0.2.html) · [EDItEUR Code List 46](https://ns.editeur.org/onix/en/46)

## 验收入口

```sh
python3 -m unittest discover -s tests -v
python3 rights.py demo --countries CA,US,GB,DE --out demo-report
```

默认七份夹具各审四国，共 28 行。自动化用例覆盖声明次序互换、ROW 00、未知地域、同类重叠和不同不可售原因、产品隔离、短标签拒绝、CLI 异常退出、CSV 引号处理以及 HTML 内嵌数据与公开示例的证据一致性。

V0 提供逐国判定、JSON Lines 和五份边界夹具。V1 提供多文件 CLI、离线浏览报告、CSV、完整 JSON、两份补充夹具和集成测试。

## V2 独立问题复验

新增缺 RecordReference 的 NZ 产品，原始 02 保留非排他结论，文件及 Product[1] 可定位源记录。Chromium 在 390×844 下实测通过“缺 RecordReference”筛到该行并按 Enter 展开；再切到加拿大冲突，展开同时读到“01 排他授权”和“02 非排他授权”。18 项 Python 测试通过。

同场用完整 Google Play ONIX 下载样本（SHA-256 `a1cf1f4e4d07f281b516d4135869419757e6cc7a937c6143f8d739548ba9b7b5`）和 Kobo 第 04 例运行 CLI。Google 原始记录 `myid.9789999999991` 声明 WORLD=01，US/CA/BR/DE 四行均为 exclusive。Kobo 的 US/CA/BR 为 exclusive、DE 为 not_for_sale，原始声明均可定位。[Google Play Books 帮助](https://support.google.com/books/partner/answer/6374180?hl=en-GB) · [Google Play 官方完整 XML 文件](https://storage.googleapis.com/support-kms-prod/OXuob0ET7TTcHUmALoK3p14kWxbJX3nvWDWQ)
