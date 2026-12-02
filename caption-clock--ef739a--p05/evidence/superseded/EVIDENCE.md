# 需求与立项

Caption Clock · 20261202-ef739a · P05 · 负责人 P05。字幕编辑在播放器里标出同一声响在字幕稿与交付视频中的两个时刻。工具读取这些独立的校时记录，把整个 SRT 的每个端点映射至成片时间，并输出可复查的时间账单。适用于内容顺序相同、时钟速率缓慢变化的版本。

## 观察与推断

一位编辑描述，统一平移 SRT 后第一条字幕与画面对上，后续仍渐渐错开。这是一个具体工作障碍。多条字幕共享同一组测量点、同一映射可以复用到多个语种，是这里的设计推断。另一个未验证条件是操作者能在两个版本找到可辨认的同一事件。资料访问于 2026-12-01 UTC。[VideoHelp 原帖](https://forum.videohelp.com/threads/413532-Help-synchronizing-subs)

## 参照与验收

| 实际查阅材料 | 对应的设计决定 | 可观察的目标 |
| --- | --- | --- |
| [Subtitle Edit Point Sync 操作说明](https://github.com/SubtitleEdit/subtitleedit/blob/main/docs/features/point-sync.md) | 单点对应同一事件的两个时刻 | 多点能精确命中，跨段字幕分别映射两个端点 |
| [Subtitle Workshop 使用手册 §2.2.4](https://github.com/dekked/subtitleworkshop/blob/master/SubtitleWorkshop/Bin/Help/Manual.html) | 用户需要知道标记范围外的计时依据 | 边界采用最近锚点的偏移，报告范围外端点 |
| [美国国会图书馆 SRT 格式记录](https://www.loc.gov/preservation/digital/formats/fdd/fdd000569.shtml) | SRT 由序号、毫秒时间行和多行正文组成 | 能重开导出文件，保留字幕编号、文本行及标签 |

项目使用原生 Python CLI、标准库与本地文件，零网络运行。与按成片剪切表删段、裁短字幕的工具相比，本项目处理同一段连续内容的两套时钟。难点是跨段区间的左右端点落在不同斜率上，以及压缩后不足一毫秒的字幕无法表示。验收包括手算时间比对、错误锚点拒绝、输出重开对照、重叠与范围外提醒以及失败后输入完好。V0 先用证据目录中的三点原型复核中点和一条跨点台词。
