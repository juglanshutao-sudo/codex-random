# 书价属地审计 · ONIX Offer Audit

出版社调整促销价格或向新市场供货时，可以用这个离线工具核对某天、某个国家收到的候选报价。报告保留供应商、带币种的金额、价格类型、生效日期、领土判断和原始节点路径。遇到同一组可比较报价时，报告列出需要人工核对的差价，不会替发行员决定采用哪一条。

## 运行

需要 Python 3.9 或更新版本，全程仅使用标准库。在项目目录运行：

```sh
python3 onix_audit.py examples/winter-offers.xml --country US --date 2016-01-02
python3 onix_audit.py examples/winter-offers.xml --country US --date 2016-01-02 --supplier "Harbour Books" --currency USD --format json > report.json
python3 -B -m unittest discover -s tests -v
```

第一条命令审查两个供应商的五个报价。美国市场适用 Harbour Books 的普通 USD 9.99、10.99 及促销 USD 4.99（限定码 08）。另外一家供应商报 CAD 13.50；币种独立于国家。ECZ 地区报价因缺少地区展开依据标记为待查。唯一一组潜在冲突列出普通价的两条路径。第二条命令只筛选 Harbour Books 的美元报价；其他记录仍保留在报告中并说明排除原因。[实际终端报告](evidence/winter.txt)

### 用行业公开实例交接

Google Play Books 指南提供美国限时折扣的四个边界日和另一个法国欧元报价。样例以独立构造的消息外壳重建指南中的金额、国家和日期，书目号与供应商为虚构。运行以下命令可以重走价格切换，并从 JSON 的 `offers` 中读取 `state == "included"` 的记录。[原始平台实例](https://support.google.com/books/partner/answer/6374180?hl=en-GB)

```sh
python3 onix_audit.py examples/retailer-guide.xml --country US --date 2016-01-02 --format json
python3 onix_audit.py examples/short-range.xml --country DE --date 2018-12-31
```

| 目标日期 | 地区 | 入选价格 |
| --- | --- | --- |
| 2015-12-20 | US | USD 9.99 |
| 2015-12-21 | US | USD 4.99 |
| 2016-01-02 | US | USD 4.99 |
| 2016-01-03 | US | USD 9.99 |
| 2016-01-02 | FR | EUR 5.00 |

短标签样例给出另一种工作流程。价格没有独立的领土、类型或币种。程序沿价格→市场→销售领土追到 DE，从消息头取 EUR 与 04，并将 24 号角色的日期区间按含首尾日解释。该日期编码方式来自 Metabooks 的公开实施指南。[公开短标签与日期区间示例](https://metabooks.com/es/ayuda/ayuda-metabooks/recommendations-for-metabooks-onix-english-only/price)

## 读报告

- `included` 表示记录满足当前查询的报价条件。`excluded` 表示至少一项明确排除该记录。`review` 表示当前证据不足。各项依据都在 `checks` 里，市场有多个可选区域时会列出每个区域的证据。
- `conflicts` 按同一产品节点、供应商角色及标识、币种、价格类型、限定码分组。只比较当前国家和日期入选的明确金额，十进制比较使 9.9 和 9.90 等价。即使只有一条入选报价，也需要另行核对库存、权利和渠道条件。
- JSON 带输入字节的 SHA-256、查询参数、记录引用和带序号的原始长/短标签位置；交接时附上同一快照即可复核。`availability` 原样保留供应状态。`notices` 保留来源缺块、供应方无价格及其 UnpricedItemType 代码。
- 输入错误（文件、XML、版本或日期不合法）写入 stderr，退出 2。成功生成报告退出 0，包括有潜在冲突、空报价或待复核记录的报告。

## 范围

支持单个 ONIX 3.0 / 3.1 产品消息、reference / short 标签、相应的标准命名空间或无命名空间。单文件上限 16 MiB，输入为一次接收的快照。单独的更新块可以查看本次声明的报价；程序不会回放历史更新以重建目录。显式国家、WORLD、CountriesExcluded 和可确定的市场继承可求值。国家查询使用两位字母、货币查询使用三位字母，V1 仅校验代码的字面形状。

常规零售价类型 01–04 与无条件、消费者 05、促销 08 的限定支持比较。优先使用价格项中的币种和类型，缺失时使用报头默认值。支持角色 14 / 15 和日精度 00，也支持 24 配合 06。区域码、细分区域、复杂销售权继承、数量/组合价格、未知价格限定和其他日期精度会要求人工复核。销售限制、消费税制度、采购合同、库存与销售权的完整判定在报价审查范围之外。XML 结构完整性和整套码表应交给专用 ONIX 校验器。数据和规则参照详见[立项依据](REFERENCES.md)。

## 研发证据

[阶段记录和运行结果](STAGES.md) · [回归样例](tests/test_audit.py) · [运行入口](onix_audit.py)
