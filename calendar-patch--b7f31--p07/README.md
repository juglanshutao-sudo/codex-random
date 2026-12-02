# Calendar Patch · 播客迁移清单

切换播客托管平台前，保存旧源和新源各一份 RSS。这个离线命令会列出可能重复发布、媒体迁移、媒体属性变化、旧源独有和身份冲突的单集，给制作人一份可留档的逐集清单。

## 快速使用

Python 3.10+，仅使用标准库。在项目目录运行：

```sh
python3 -B calendar_patch.py examples/before.rss examples/after.rss
python3 -B calendar_patch.py examples/before.rss examples/after.rss --json > migration.json
python3 -B calendar_patch.py examples/before.rss examples/after.rss --check
python3 -B -m unittest -v
```

前两条成功返回 0。第三条对演示返回 1，表示有优先核对项。输入读取或解析失败返回 2。生产使用时将参数替换为同一节目的两个本地 RSS 2.0 快照。输入限每个 32 MiB，支持一个无命名空间的 RSS channel，排除 DTD。工具读取本地文件，运行期间无需联网。

## 演练与读法

原创演练《潮汐笔记》两版各有七集。《暗流》迁移后沿用媒体地址，GUID 从 `tide/2` 变为 `host-b/2`，可能被客户端视为新集。先检查是否能恢复发布时的 GUID。《交汇线》的南北两集互换媒体地址，两份快照共四条记录同组，清单列出联系它们的四条身份线索。应逐条听查对应音频；只按 GUID 配对会漏掉该事故。示例域名使用保留域，不提供可播放音频。

| 结果 | 判定和操作 |
| --- | --- |
| review | 重复、相互矛盾、格式异常或无可用身份。原始单集编号保留在同一组，交给制作人核对。 |
| guid-changed | 媒体地址一致，GUID 新增、移除或改变。可能造成重发。 |
| media-url-changed | GUID 一致，媒体地址新增、移除或改变。检查新音频。 |
| media-attributes-changed | 媒体地址相同，但 RSS 声明的字节数或 MIME 类型变化。核对供应商是否替换音频或修订声明。 |
| metadata-changed | 身份字段一致，标题或发布日期原文改变。 |
| old-only / new-only | 一侧独有。核查截断历史、确有增删，或两个键同时变化。 |
| unchanged | 所比较的字段相同。终端汇总数量，JSON 列出每组。 |

每集使用对应 feed 的 1 起始序号，例如 `old:3`。只在同类型的 GUID 或绝对 HTTP(S) 媒体 URL 之间精确匹配。GUID 区分大小写；URL 的参数和百分号编码参与比较。不会依据相似标题自动归并。并查集合并共享键的所有记录；同一侧超过一条必须核查。一对一匹配同时保留依据（`match_basis`）和缺少的身份字段（`missing_identity`）。如果某集两边都缺 GUID，媒体地址仍可将它们配成一组；即使对比字段完全一致，终端仍显示缺少 GUID，`--check` 返回 1。格式异常的地址保存在 `rejected_enclosures`，用于人工定位。

优先核对的条件包括 review、guid-changed、old-only、media-attributes-changed，或任一侧缺少有效 GUID / 媒体地址。每组只计一次，完整清单可用 `needs_attention` 过滤。普通媒体 URL 更换仍显示在清单中。如果同一项同时改动 GUID 和媒体属性，主状态优先报告 GUID，`changes` 仍保留其他差异。JSON 格式版本为 2，包含快照哈希、组内证据和内容原值。

### 检查上线前的三个问题

```sh
python3 -B calendar_patch.py examples/readiness-before.rss examples/readiness-after.rss --check
```

这次演练前后各 3 集，返回 1。先为《潮声先导》核对两版均缺少的 GUID，再为《海面以下》补上新源缺失的媒体地址，最后确认《暗流》同一 URL 的声明从 1000 字节、audio/mpeg 变为 2048 字节、audio/aac 的原因。每组原始记录与匹配依据见[终端结果](evidence/readiness.txt)和[JSON](evidence/readiness.json)。

## 范围与证据

两个快照只能证明记录的出现、消失或字段变化。截断旧集、同时更换 GUID 和媒体地址、多个节目错误复用一个地址，均可能需要人工追溯。当前版本比较媒体 URL、GUID、标题、发布日期原文，以及同一媒体地址的长度与 MIME 类型原文。声明值相同仍可能对应不同音频字节。媒体文件内容、客户端播放记录和源站 301 需另行核查。项目源码、示例和测试均为本批原创。

- [公开需求与参照](evidence/references.md)
- [阶段记录](evidence/stages.md)
- [实际终端演示](evidence/demo.txt)，[完整机器清单](evidence/demo.json)，[回归输出](evidence/v3-tests.log)

## 本批独立验收

已验证源码版本 [`8b0402bf31`](https://github.com/juglanshutao-sudo/codex-random/tree/8b0402bf312f86a6b00b50f6ec1074525e9c0ffe/calendar-patch--b7f31--p07)。独立审查记录见 [P07-accept_calendar](../_lab/batches/20261201-b7f31/reviews/P07-accept_calendar.md)、[P07-root](../_lab/batches/20261201-b7f31/reviews/P07-root.md)。
