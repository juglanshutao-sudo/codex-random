# 来源、需求与可复现依据

## 立项

对象为维护机构知识库聚合副本、已有本地 HTTP 抓取日志的操作员。要完成从定位断点到恢复：核对 Identify、载入最后已提交的同源水位、重放初始请求及续页、区分重复与终页、在失败时重开原窗、导出有来源页的增删和冲突，以及下一条 GET。预定门槛为两页中断、重复、令牌保留字符、坏令牌、跨窗边界、删除和同戳异文都有可运行反例；至少一次真实响应走同一入口。

邻近作品 folio-sort（20261201-c1d9afb7-P05）核对一批 MARC 标识；shard-cutoff（20261202-18dc73-P02）按分数上界停止分片分页。本项目以协议请求链和时间窗提交为操作对象。最大不确定性包括没有排序保证、复用与失效的令牌、日期粒度、删除保留策略和变化中的仓库。运行依赖为 Python XML、URL、JSON 与哈希标准库。

## 查阅与比较（2026-12-02 UTC）

| 参考与阅读范围 | 实际能力、采纳与差距 |
|---|---|
| [OAI-PMH 2.0](https://www.openarchives.org/OAI/openarchivesprotocol.html)，§2.5–2.7、§3.1–3.5、§4.5 | 规定删除头、包含端点、流控、终结标志与独占参数。工具保存其证据；未实现全套 XSD 检验或全部 OAI verbs。 |
| [OAI 收割器指南](https://www.openarchives.org/OAI/2.0/guidelines-harvester.htm)，§3、§6.1–6.2 | 建议按粒度重叠，令牌失效重开。工具对已过去的有界区间使用包含式衔接；迟报窗口的长度仍由维护者选择。 |
| [Metacat OAI-PMH Provider and Harvester](https://data.esa.org/esa/docs/oaipmh.html)，ListRecords 请求、Harvester 的参数表、错误表 | 手册列出 metadataPrefix、setSpec、时间范围以及 badResumptionToken/noRecordsMatch 的真实调用工作流。工具从相同输入导出恢复凭证；本项目没有 Metacat 的定时运行、入库组件。 |
| [Sickle BaseOAIIterator 与记录迭代器](https://github.com/mloesch/sickle/blob/master/sickle/iterator.py)，_get_resumption_token、_next_response、OAIItemIterator.next | 读取来源实现，核对真实迭代器只在续页发送 verb 和 token，且有独立的删除过滤行为。本项目保留删除、失败尝试和逐页清单；Sickle 更适合在线迭代以及对象映射。没有复制其实现。 |

Metacat 的命令与上面的 Zenodo 交互是可核对的工作流和协议事实。机构可能需要据此恢复失联任务，是立项推断，本次未访谈使用者，也未测试某个机构的生产作业。

## Zenodo 实录

端点 [https://zenodo.org/oai2d](https://zenodo.org/oai2d?verb=Identify)。以下均为 2026-12-02 UTC 的公共 GET；日期/时间对应服务器 responseDate。Zenodo [General Policies 的 Metadata access and reuse](https://about.zenodo.org/policies/) 将元数据以 CC0 许可（电子邮件除外）。收录的单条 oai_dc 元数据经检查无邮件，无论文正文或记录文件。打包的 Identify 把联系邮箱替换为保留域 example.invalid。合成市政归档库及所有演示记录均为原创。原始大页仅本机运行，仓库保留输入哈希和派生统计。

| 服务器时间 | 请求、结果与追溯 |
|---|---|
| 18:46:01 | `?verb=Identify`，报告秒粒度和删除策略 no。原始输入 SHA-256 `fd9dfd2921ff3d00f27bf639ba315664479477571917baf13a73dfe33fc93b34`。 |
| 18:47:54 | `?verb=ListRecords&metadataPrefix=oai_dc&from=2014-02-03&until=2014-02-03`，noRecordsMatch，没有回显参数，按独立请求日志恢复。有界空窗已闭合，字节原样封装于 demo/zenodo/empty.xml。 |
| 18:48:21 | `?verb=ListRecords&metadataPrefix=oai_dc`，50 条，非空令牌 502 字符，估计总数 9,143,160。用完整响应执行程序。见 [实测](zenodo-full-original.json)。 |
| 18:50:44–46 | 再次请求无界首批，马上提交其不透明令牌，50 + 50 条，100 个独特版本，未闭合。见 [两页实测](zenodo-two-live-pages.json)。估计总数变化为 9,143,181。 |
| 18:50:44 | `?verb=ListRecords&metadataPrefix=oai_dc&from=2024-12-13T02%3A04%3A54Z&until=2024-12-13T02%3A04%3A54Z`，1 条，单页闭合。实际完整 XML 打包于 demo/zenodo/one-second.xml。 |
| 18:54:02 | 独立运行交付的 capture.py 抓取同一历史秒，随后运行 turnback.py。返回同一标识 1 条及该秒水位。新响应 SHA-256 `b4413b51aa65d8221d52e3718195b6062ff1b6960308e7e7c6f9477352156900`。 |

从 README 的联网步骤采集后，以下命令用原始整页重算指标；时间参数换成新抓取的最后一份响应的 responseDate。令牌和排序随服务器状态变化，不要求刷新后字节哈希相同。

```sh
python3 evidence/verify_full.py my-two-pages/identify.xml my-two-pages/page-1.xml my-two-pages/page-2.xml --as-of 2026-12-02T18:50:46Z
```
