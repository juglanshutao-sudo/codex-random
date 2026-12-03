# 收割中断回执 · Harvest Turnback

维护机构库镜像时，一批元数据落盘并不能回答「下次从哪里收起」。这个 Python 命令读取实际发出的 GET 请求、保存的 OAI-PMH 响应和上次水位，输出能重放的下一条 URL、已闭合时窗、逐条变更与冲突证据。

## 立即体验

Python 3.9+，仅使用标准库。在本目录运行。以下均可离线执行。

```sh
python3 turnback.py demo/interruption/incomplete.json --as-of 2026-09-09T10:13:00Z
python3 turnback.py demo/interruption/bad-token.json --as-of 2026-09-09T10:13:00Z
python3 turnback.py demo/interruption/completed.json --as-of 2026-09-09T10:13:00Z --next-until 2026-09-06 --out receipt.json
python3 turnback.py demo/zenodo/one-second.json --as-of 2026-12-02T18:50:44Z
python3 -B -m unittest -v
```

| 打开哪份输入 | 可以核查什么 |
|---|---|
| `incomplete.json` | 页一录入两次，水位仍在 9 月 1 日。下一条请求只带 verb 和编码后的原令牌。 |
| `bad-token.json` | 服务器退回 badResumptionToken，下一条恢复原集合、格式、起止日期。 |
| `completed.json` | 第二次尝试收到空令牌末页，第二个重叠时窗又收到删除和同戳异文。水位推进至 9 月 4 日，输出 4 个观察版本和 1 组冲突。 |
| `demo/zenodo/one-second.json` | Zenodo 的单秒实录闭合，提取 1 个标识。实录的另一份 `empty.json` 展示初始请求收到 noRecordsMatch 的闭合路径。 |

[完整演示回执](demo/interruption/receipt.json) · [真实记录回执](demo/zenodo/one-second-receipt.json) · [真实空窗回执](demo/zenodo/empty-receipt.json)

## 用自己的日志

将 Identify XML 和每个响应存盘。按实际发送顺序写 JSON，文件路径相对于清单文件。每份清单只跟踪一个仓库、格式和可选集合。已有水位可以直接复制同一来源旧回执的 `checkpoint`。删除该字段会从第一个给定窗口开始记账。

```json
{
  "identify": "identify.xml",
  "scope": {"metadataPrefix": "oai_dc"},
  "windows": [{
    "from": "2014-02-03", "until": "2014-02-03",
    "pages": [{
      "url": "https://zenodo.org/oai2d?verb=ListRecords&metadataPrefix=oai_dc&from=2014-02-03&until=2014-02-03",
      "response": "empty.xml"
    }]
  }]
}
```

运行 `python3 turnback.py journal.json --out receipt.json`。复制 `next_request` 可继续收割，将发出的 URL 和收到的 XML 追加到同一窗口，再运行命令。空 `pages` 生成起始请求。若刚完成时窗，指定 `--next-until` 即会生成下一次从已覆盖端点开始的重叠请求。原窗口与新窗口均含端点。客户端根据到期时间或截止日期尚未结束而要求重开时，继续把新首批和后续响应追加到原窗。前一次尝试的记录会保留。日级和秒级的水位不可混用。默认按当前 UTC 时间判断令牌是否已经过期，`--as-of` 可重演历史时刻。

联网抓取新样本时指定尚不存在的目录。命令先保存 Identify，再至多抓取给定页数。每次成功取得响应即更新请求清单，便于中断后检查。

```sh
python3 capture.py https://zenodo.org/oai2d my-second --from 2024-12-13T02:04:54Z --until 2024-12-13T02:04:54Z --pages 2
python3 turnback.py my-second/journal.json --out my-second/receipt.json
python3 capture.py https://zenodo.org/oai2d my-two-pages --pages 2
python3 turnback.py my-two-pages/journal.json
```

## 从一次中断保存可继续使用的断点

`recover.py` 根据清单生成一条 GET，实际执行这一次请求，将完整历史、原始 XML、更新的水位和本次交接记录放入新 ZIP。解开后的 `journal.json` 可以再次传给同一命令。该归档有真实输入，换机器也能离线复算。联网只需指定 `--out` 和起始清单；要从已结算窗口进入下一窗，额外给 `--next-until`。

```sh
python3 recover.py demo/zenodo/one-second.json --next-until 2024-12-13T02:04:55Z --out advanced.zip
python3 -m zipfile -e advanced.zip advanced
python3 turnback.py advanced/journal.json --out advanced/recomputed.json
```

已有抓取日志时，可以离线导入真实发送 URL 和相应响应。下例从坏令牌回执开始，先重开原窗、再完成续页，连续两步均可在本地重演。

```sh
python3 recover.py demo/interruption/bad-token.json --as-of 2026-09-09T10:13:00Z --reply demo/interruption/restart.xml --request-url 'https://catalog.example.org/oai?verb=ListRecords&metadataPrefix=oai_dc&set=maps&from=2026-09-01&until=2026-09-02' --out reopened.zip
python3 -m zipfile -e reopened.zip reopened
python3 recover.py reopened/journal.json --as-of 2026-09-09T10:13:00Z --reply demo/interruption/terminal.xml --request-url 'https://catalog.example.org/oai?verb=ListRecords&resumptionToken=new%2F%2B%3D%3D' --out closed.zip
```

每个 ZIP 的 `transfer.json` 记录实际 GET、响应哈希、窗口/尝试/页号、前后水位与版本数；`receipt.json` 给出逐条清单。原始 XML 按内容 SHA-256 命名，相同响应只存一次。任一步的 URL、回显、记录头或 XML 校验失败会退出 2。发布新 ZIP 使用文件系统的原子硬链接，目标系统需支持同目录硬链接；并发争用同一输出名时只会产生一个完整包。重放脚本按次操作，不负责定时重试或自动处理 HTTP 503。

[下载本次真实 Zenodo 恢复包](demo/zenodo/advanced-recovery.zip) · [单步增量交接实录](evidence/v3-live-transfer.json)

Zenodo 也会通过 HTTP 422 返回合法 OAI 空窗。联网命令会记录 HTTP 状态，并核对 XML 的 OAI 命名空间、UTC 时间、端点、请求回显和错误类型。初始列表仅接受 noRecordsMatch，续页仅接受 badResumptionToken；这两种结果可以通过正常 HTTP 响应、HTTP 400 或 HTTP 422 传递。鉴权、限流、代理页及 5xx 会停止操作。capture 保留先前取得的有效页，recover 仅在此次证据校验通过后发布新 ZIP。

[下载经过 HTTP 200 和 422 两步恢复的真实 ZIP](demo/zenodo/empty-recovery.zip) · [对应请求、原始响应哈希和水位](evidence/v4-zenodo.json)

## 读回执

- `windows[].pages` 给出原始页号、尝试号、响应字节 SHA-256、行数和服务器提供的令牌属性。`coverage_commit` 需要由核对过的同一请求链闭合，并且整个请求时窗在第一次响应时已过去。
- `checkpoint` 绑定协议端点、metadataPrefix 和可选 set。列表页漏失、令牌失效、开放式查询以及仍在进行中的日期均无法产生新的覆盖水位。输入链错接、回显矛盾、越窗记录或错误 XML 会使命令以 2 退出。
- `changes` 按标识、datestamp、状态、集合成员和 XML 内容指纹合并。`upsert` 表示观察到有效元数据，`delete` 表示服务器明确返回删除头。对同一个标识若有多个时间戳，则各自保留；若同一时间戳有多个版本，则另外进入 `conflicts`，没有任意挑选胜者。
- `seen` 把每个版本追溯到具体窗口、尝试与页号。`in_completed_attempt` 指示该版本是否在闭合尝试中出现。中断前实际观察到、重开后再未返回的版本仍可查。冲突包括这些观察，应结合页证据判断。
- 无界列表适合诊断和取样。终页并不足以推导它下一次应从哪个日期开始。收到 OAI 协议错误且服务端省略全部请求属性时，用独立留存的请求 URL 与响应端点匹配；保有不完整或矛盾的回显会被拒绝。

指定集合时，每个返回头须属于该集合或冒号分隔的后代，删除头也需给出可核查的成员信息。声明删除策略 no 的仓库若返回删除头，整份日志会被拒绝。输出路径若与清单、Identify 或任一原始响应同一 inode，会拒绝写入。

删除信息受 Identify 的 `deletedRecord` 限制。Zenodo 在实录中声明 `no`，缺席本身不证明删除。多个操作落在同一日或秒时，服务器可能仅暴露最终状态。收割结果取决于服务端可见性，包括迟报或回填的记录。不同 XML 空白、元数据中 QName 字符串或记录序列化差异可能需要人工判断。日志和响应均为可信本地输入；整份清单的索引保存在内存中。每份回执仅对本次载入日志中的版本去重；跨运行识别边界旧版本时，将相应重叠窗口保留在清单中。

[工作流依据、参考项目、样本许可与原始哈希](evidence/provenance.md) · [阶段和版本记录](evidence/stages.md) · [独立评审入口](reviews/)

[独立终验与受审提交](reviews/accepted.md)
