# P06 · 多人忙时排期产品评审

**判定：已确认来源的忙时排期通过，简报指名的跨工具交接与重复主体判定须修订。** 四个输入片段能给出可复核的起点和共阻者。把 Busy Veil 的原始分享件直接交给程序，会在排期前被拒绝。

非作者独立实测于 2026-12-03。评审对象为 V1，提交 `ba83e221ecc55c263254053181c03163147c4b0f`，项目树 `cc67905d334b5ede0a9adf03658a21b4b417dc23`。使用 `git archive <提交>:quorum-window--b32bae--p06` 导出到新临时目录，与同提交 `briefs/P06.md` 核对。使用 Python 3.12.14 标准库，时间均为 UTC。

## 召集人能得到的决定

```sh
python3 -B test_quorum.py
mkdir -p reviewed
python3 -B quorum.py plan examples/fragments.json --save reviewed/fragments.json > reviewed/plan.txt
python3 -B quorum.py show reviewed/fragments.json > reviewed/show.txt
cmp reviewed/show.txt reviewed/plan.txt
python3 -B quorum.py explain reviewed/fragments.json 2026-12-03T09:30:00Z --policy lenient
python3 -B quorum.py plan examples/rfc-reply.json
```

9 个测试通过。20 分钟、两人的四片段清单在严格策略下共阻挡 4195 秒，唯一可约起点范围为 10:15:15–10:35:00。宽松策略共阻挡 2695 秒，并增加 09:40:00–09:50:20。报告重开文本与原输出逐字节一致。09:30 的宽松候选得到 `available=false`；解释中连续两段分别为 300、120 秒且阻挡者均为 A、B，接下来 180 秒只有 A，再接两个 300 秒的无阻挡段。这既能解释为何不能订，也能指出须找谁协调。

另核对 RFC 的公开回复例。08:00–20:00 的单人时窗中，09:00–10:00 和 14:00–14:30 共 90 分钟被阻，08:00 是第一个一小时会议唯一能填满首段空档的起点。输入折行和 `PT1H`、`PT30M` 时长均被正确合并、展开。覆盖与硬忙优先级来自 `timeline.timeline` 的逐人状态，导出的报告经 `read_report` 重新计算区间。[RFC 5546 §4.3.3](https://www.rfc-editor.org/rfc/rfc5546.html#section-4.3.3)

## 实际发布件的交接

使用同仓库 `busy-veil--62de97--p07/examples/shared.ics` 的原始字节，Git blob 为 `6c26c1ab83f78ded80b68623a4ab1d5d71ae9b53`，与本次固定提交的树记录相同。282 字节，SHA-256 为 `5ae37863bd103df551b107650fc68d28a4c4f3ff3af30e689fb79985c0147255`。发布件提供 DTSTART、DTEND、UID、DTSTAMP 和一条 FREEBUSY，覆盖 14:00–18:00、忙至 16:30。文件保留脱敏设计，省去 METHOD 与 ORGANIZER。[Busy Veil 的实际导出](https://github.com/juglanshutao-sudo/codex-random/blob/main/busy-veil--62de97--p07/examples/shared.ics)

将原件存作 `reviewed/peer.ics`，使用这份 `reviewed/peer.json` 运行 `python3 -B quorum.py plan reviewed/peer.json --save reviewed/peer.report.json`。

```json
{"start":"2026-11-02T14:00:00Z","end":"2026-11-02T18:00:00Z","minutes":60,
 "people":{"A":[{"file":"peer.ics","complete":true}]}}
```

| 同一清单指向的文件 | 退出码 | 实际输出 |
|---|---:|---|
| 原样的发布件 | 2 | `输入错误 · A-1 缺少 METHOD` |
| 副本仅在 VFREEBUSY 之前加入 `METHOD:PUBLISH` | 2 | `输入错误 · A-1 缺少 ORGANIZER` |
| 另一副本再在 DTSTAMP 前加入 `ORGANIZER:mailto:room@example.test` | 0 | 两种策略均阻挡 150 分钟，可约起点 16:30–17:00 |

第二、三行只用于定位条件。修改文件会改变原始散列，添加的主体由评审者假设。现行 README 如实说明了输入限制，但简报的“可消费它的输出”在产品入口尚未兑现。应为此发布格式提供明确的本地来源绑定方式，记录原件散列与召集人依据，缺绑定时继续提示，保留对请求、失败和未知覆盖的既有判断。

**复验标准。** 直接使用同一份 282 字节原件，命令行可以通过清单绑定本地代号和出处，保留上述 SHA-256，并得到 16:30–17:00。未明确完整性、输入显式为 REQUEST、来源绑定冲突时不得给出可约结论。

## 同一主体能被列为两位必到者

从上表第三行的有效副本再复制一份。保留 UID、忙时及邮箱本地部分不变，只将组织者从 `mailto:room@example.test` 改成 `MAILTO:room@EXAMPLE.TEST`。在上方清单将 A 映射到原副本、另加 B 指向新副本且 `complete=true`。用同一条 `plan` 命令得到退出 0、`必到者 A / B`，并宣称两人均可于 16:30–17:00 开会。对照组把 B 也指向同一原副本，得到退出 2 和 `输入错误 · B-1 主体已分配到另一个代号`。

`snapshots.snapshot` 返回原文 owner，`quorum.plan` 用字符串等值判断身份。此例只改了 URI scheme 和邮箱域名的大小写。建议按所支持地址类型规范化等价部分，保留邮箱本地部分，并处理同代号多片段的正向合并。**复验标准**为以上两种同主体、双代号写法都拒绝；同一代号的两个等价地址通过，不误合并两个不同主体。此轮未实接 Google 或 Microsoft 服务，其文档仅用于参照。[RFC 3986 §6.2.2.1](https://www.rfc-editor.org/rfc/rfc3986.html#section-6.2.2.1) · [RFC 5321 §2.4](https://www.rfc-editor.org/rfc/rfc5321.html#section-2.4)
