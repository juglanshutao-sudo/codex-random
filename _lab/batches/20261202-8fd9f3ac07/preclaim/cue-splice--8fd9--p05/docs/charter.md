# 重剪字幕 · Cue Splice

P05 · 20261202-8fd9f3ac07 · 作者 p05 · 本地命令行实用软件

## 哪一步费时

讲师已有带字幕的母版，发布预告时先放结尾再讲开头，最后重播一句。用统一偏移量只能校正其中一段。MacCaption 的 Assemble Captions 根据剪辑决定表重组字幕，说明这一步已经是实际后期工作流程。Subtitle Edit 的 Cut Video 也提供与切后视频同步输出字幕的选项。两处为产品文档证据，未做访谈或用户量调查。[MacCaption 指南，Assemble Captions](https://www.telestream.net/pdfs/user-guides/MacCaption-UserGuide-7.0.8.pdf#page=148) · [Subtitle Edit，Cut Video](https://subtitleedit.github.io/subtitleedit/features/cut-video.html)

## 参照和取舍

| 查阅的原始资料 | 做法与差距 | 本工具的对应决策 |
|---|---|---|
| [W3C WebVTT 候选推荐草案](https://www.w3.org/TR/2026/CRD-webvtt1-20260520/) | 文档可有可选 ID、多行文本、重叠 cue、设置、注释及复杂样式 | 保留受支持正文与设置、重复 ID 用源序号消歧；超出可安全转写的时间标签等特性给出错误 |
| [OpenTimelineIO Time Ranges](https://opentimelineio.readthedocs.io/en/latest/tutorials/time-ranges.html) | 区分素材和父轨道坐标，紧接处结束点独占 | 每次映射显式保存两套坐标；单轨、等速、硬切、毫秒整数，自定义小型 JSON 表，不声称兼容 OTIO 文件 |
| [Subtitle Edit，Cut Video](https://subtitleedit.github.io/subtitleedit/features/cut-video.html) | 剪去或保留片段，随成片写同步字幕 | 无需解码媒体，字幕和来源账本成对交付，剪掉的原条目可以查到 |
| [MacCaption 用户指南](https://www.telestream.net/pdfs/user-guides/MacCaption-UserGuide-7.0.8.pdf#page=148) | 已有母版字幕与剪辑表配套工作，工业输入包括 FCP XML | 只接收已换算的毫秒保留区间清单；支持复用同一素材区间 |

## 承诺、困难和可证伪条件

输入单份 UTF-8 WebVTT 与依序播放的源区间。输出 UTF-8 可播放 WebVTT、结构化 JSON 追溯账本。支持截短、跨切点拆分、丢弃、换序、重复、源时间重叠；每条片段可按源序号和原 ID 查回源区间与裁切前区间。未选片段不会生成零时长字幕。正文缺少逐词对齐时，截短字幕保留原文并提示人工通读。

难点一是联结相同时间、重复原 ID 和重复镜头后，仍能唯一定位输出。难点二是重叠字幕、空镜头与边缘恰好相接时，时间轴不能多出一毫秒。V0 用小整数穷举把每一毫秒当真值，比较映射区间、持续时间及反查。任一反例即失败。V1 通过真实已发布且可合法复用的字幕样本，重新打开输出并核对每行 ID、区间和正文。错误输入必须保留既有文件，独立复核需覆盖非法输入。V2 修复实际评审发现；V3 缩小参照差距，优先用真实文件复验和改善较长节目中的处理成本。

只需 Python 3 标准库。可逆指任意输出毫秒可换算回源坐标；按源素材查输出可能有零到多处命中。作品聚焦字幕制作，与库内互动艺术和视觉工具的操作、机制和产物不同。

## 素材探测与归属

2026-12-01 UTC 查阅上述资料，并通过受限只读请求取得 MDN 正在其示例中使用的英文字幕。文件含开头测试 cue、行间 NOTE、多行对白，适合核对现实文件中混杂的格式。配套剪辑表由本项目编写，属于检验剪辑方案。影片版权 © Blender Foundation，CC BY 3.0。最终样本保留出处和文件摘要。[MDN 示范页](https://developer.mozilla.org/en-US/docs/Web/Media/Guides/Audio_and_video_delivery/Adding_captions_and_subtitles_to_HTML5_video) · [原始字幕](https://developer.mozilla.org/shared-assets/misc/sintel-en.vtt) · [影片授权](https://durian.blender.org/about/)
