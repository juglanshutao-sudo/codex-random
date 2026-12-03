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

## V3 混合目录复验

在一个批次审阅三个输入文件。五个产品 × CA、NZ 共十行，其中七行需处理。缺号两行、同号四行、权利冲突两行；其中加拿大 SHARED-17 同时命中重号和冲突，按行只计一次。加拿大与新西兰两行来源属于同一产品时不会互相触发重号。

| 定位 | 依据 | 预期结果 |
| --- | --- | --- |
| pacific.xml · Product[1] · NZ | 无 RecordReference，NZ=02 | 缺号；保留非排他 |
| atlantic.xml · Product[1] · CA | 与 pacific.xml · Product[2] 同号 SHARED-17；本行 WORLD=02 | 重号；保留非排他，可跳到另一来源 |
| pacific.xml · Product[2] · CA | WORLD=01 与 CA=02 同时覆盖加拿大 | 重号及权利冲突；保留双方路径、代码和中文含义 |
| atlantic.xml · Product[2] · NZ | 三个显式国家之外使用 ROW=03 | 明确不可售，处理项为空 |

21 项标准库测试通过。测试逐行对齐 JSON、CSV、内嵌 HTML 的来源、结论、待修理由、同号位置及解释，并在临时副本补缺号、分开重号、补上国家排除后，复跑同一 CLI 确认 10 行全部清空待修项。官方 Google Play 原始 XML 与 Kobo 夹具另外复跑八行，得到上节记载的原始类别和结果。

在实际 Chromium 的 390×844 及 1280×880 视口中，使用键盘依次跳到缺号行、冲突行以及另一份文件的重号产品；验证搜索空结果时导航禁用，两种宽度均无横向溢出。截图记录了聚焦加拿大重号／冲突行的状态。[手机截图](evidence/review-390.png) · [桌面截图](evidence/review-1280.png)

```sh
python3 -m unittest discover -s tests -v
# 可选浏览器复验。需 Playwright 与 Chromium，主工具及单元测试均只需 Python 标准库。
python3 tests/browser_report.py --shots /tmp/onix-browser-proof
# 完整官方 XML 可另存于本地；探针先核对摘要再运行八行 CLI 断言。
curl -fL 'https://storage.googleapis.com/support-kms-prod/OXuob0ET7TTcHUmALoK3p14kWxbJX3nvWDWQ' -o /tmp/onix-google.xml
python3 tests/verify_google.py /tmp/onix-google.xml
```
