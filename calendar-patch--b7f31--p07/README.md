# Calendar Patch · 播客迁移清单

切换播客托管平台前，保存旧源和新源各一份 RSS。这个离线命令会列出可能重复发布、媒体迁移、旧源独有和身份冲突的单集，给制作人一份可留档的逐集清单。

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
| metadata-changed | 身份字段一致，标题或发布日期原文改变。 |
| old-only / new-only | 一侧独有。核查截断历史、确有增删，或两个键同时变化。 |
| unchanged | 所比较的字段相同。终端汇总数量，JSON 列出每组。 |

每集使用对应 feed 的 1 起始序号，例如 `old:3`。只在同类型的 GUID 或绝对 HTTP(S) 媒体 URL 之间精确匹配。GUID 区分大小写；URL 的参数和百分号编码参与比较。不会依据相似标题自动归并。并查集合并共享键的所有记录；同一侧超过一条必须核查。没有 GUID 但拥有唯一相同 URL 的两条记录可以按此 URL 配对，JSON 的 evidence 会标明唯一依据。快照哈希、组内证据和逐项原值见完整 JSON。优先核对计数涵盖 review、guid-changed 和 old-only。

## 范围与证据

两个快照只能证明记录的出现、消失或字段变化。截断旧集、同时更换 GUID 和媒体地址、多个节目错误复用一个地址，均可能需要人工追溯。V1 比较媒体 URL、GUID、标题和发布日期原文。媒体文件内容、客户端播放记录和源站 301 需另行核查。项目源码、示例和测试均为本批原创。

- [公开需求与参照](evidence/references.md)
- [阶段记录](evidence/stages.md)
- [实际终端演示](evidence/demo.txt)，[完整机器清单](evidence/demo.json)，[回归输出](evidence/v1-tests.log)
