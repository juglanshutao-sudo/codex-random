# 图集核对台 · Storyboard Atlas Audit

视频编辑交付播放器的进度条预览时，把 WebVTT 和缩略图放在本地，运行一次命令即可定位缺图、越界裁切、时间重叠和空窗。报告提供 cue 时间行的原始行号、毫秒区间和实际图像尺寸。可用 JSON 把逐条结果交给发布系统，或按时间在剪辑软件里找回出错的镜头。

## 第一次核对

需要 Python 3.10+ 和 Pillow 10+。在本目录执行以下命令。

~~~sh
python3 -m pip install -r requirements.txt
python3 atlas_audit.py examples/ready.vtt --end 00:10.000
python3 atlas_audit.py examples/damaged.vtt --end 00:10.000
python3 atlas_audit.py examples/damaged.vtt --format json > audit.json
python3 -m unittest -v
~~~

第一份用例的 4 个预览覆盖十秒。第二份的第 6 行裁切右缘到了 241，实际图宽为 240；同一行又重叠半秒。第 9 行所指的图未随包交付，时间表在 5.000–5.750 秒留白。把它与 ready.vtt 对照即可逐项修正后重跑。命令返回 0 表示全部检查通过，1 表示输入内有待处理项，2 表示参数或文件读取失败。[可直接检查的图集](<examples/atlases/Field Notes.jpg>) · [最终故障报告](evidence/v3-damaged.txt)

## 从时间点导出实际预览

~~~sh
python3 atlas_audit.py examples/ready.vtt --preview-at 00:02.500 > frame.png
~~~

这个时刻恰好进入第二格，输出可单独打开的 120×60 PNG。与播放器一样按当前时间选择 cue，再从实际图集解码裁切。适合在交接时附上一张可见证据，或复核换图边界。输出保留透明度；动图使用第一帧。区间空缺、多个候选、越界、文件缺失和实际像素无法解码时返回 1，诊断写入标准错误，标准输出为空。这个命令的退出状态只表示所选时刻能否导出；整轨验收使用普通审计命令。[示例成图](examples/preview-2.500.png)

## 核对自己的发布目录

~~~sh
python3 atlas_audit.py release/tracks/preview.vtt --root release --start 10:00.000 --end 12:30.000
~~~

每个 cue 可以是整张图，或带有整数像素片段的图，如 `../img/reel%201.jpg#xywh=0,60,120,60`。像素前缀 `xywh=pixel:` 也可读取。分量名和值支持 UTF-8 百分号转义，如 `#%78ywh=pixel%3A0%2C60%2C120%2C60`。先分割字面等号和与号，因此编码后的这两种字符仅代表数据。本配置要求每条 cue 恰好一个空间维度，重复、缺失或不完整的分量会报错。相对路径从 VTT 所在目录出发，查询串作为版本标记忽略。本地根默认是 VTT 的父目录；若目录结构使用兄弟目录或站点绝对路径，传入发布目录作为 `--root`。解析路径中的符号链接后检查根边界。远程 URL 报 external，离线执行时不发请求。

时间窗口使用半开区间，开始默认为零，结束默认使用最后一个有效 cue 的终点。想核查尾部空窗时传入视频终点。剪出的片段可传入非零起点。按时间排序后维护最远结束点，因此大区间包含多个短区间时仍能定位重叠，原文件倒序另报 order。时间窗只裁剪时间诊断，文件内的所有图片引用均做检查。

JSON 的 cues 含 line、start_ms、end_ms、reference、asset、size、crop 和 verified；issues 含稳定诊断码、行号和适用的时间区间。普通审计读取 JPEG、PNG、WebP 和 GIF 的物理像素头。按时刻导出还会解码该图像的像素。坐标按文件原始朝向解释，人工可打开导出的 PNG 判断内容是否对应镜头。当前审计配置为静态图片、整图或整数像素四元组、单行 URL。百分比片段、网络资源和 MPEG-TS 时间映射会标记待处理；实际播放器回放和网络鉴权需要在部署环境确认。审计对越界裁切、单预览轨重叠采用严格发布条件。

## 工作流与参照

以下资料于 2026-12-01 核对。播放器文档证实，编辑需要同时交付按时间取图的 VTT、相对路径和图片。文件移动与重新打包可能使其不同步，是本项目从该工作流作出的推断。可观察的改善是用一次离线运行把四类已植入故障全部定位。

| 参照与观察 | 用在核对台中的选择 | 差距 |
| --- | --- | --- |
| [JW Player Android 缩略图指南](https://docs.jwplayer.com/players/docs/android-add-preview-thumbnails) 显示相对 VTT 的逐图或图集示例，上传转码可生成缩略图轨 | 同时接受整图及图集，按 VTT 的本地位置找文件 | 实际 SDK 能显示悬停效果及处理线上媒体 |
| [Plyr 预览缩略图](https://github.com/sampotts/plyr#preview-thumbnails) 展示按 xywh 映射进度条及多分辨率预览 | 用公开 100p 实例实测 184 条、4 张 JPEG，并核对八个换图边缘时刻的实际像素 | 每次审计一个分辨率，不选择画质 |
| [W3C WebVTT](https://www.w3.org/TR/webvtt1/) 规定时间戳、标识符、注释与元数据 cue | 保留时间行位置并允许短、长时间戳 | 聚焦缩略图元数据；不执行字幕布局 |
| [W3C Media Fragments](https://www.w3.org/TR/media-frags/#naming-space) 规定空间片段，可以裁短超界区域 | 对比图集原始宽高，显式报告编辑交付中的越界 | 规范还定义百分比坐标和播放器的裁短行为 |

公开样本在测试时从 Plyr CDN 下载，没有在包内复制。以下命令可在联网环境重新取得文件并核对版本。仓库内的小型图集为本项目绘制，支持离线验收。

~~~sh
mkdir -p /tmp/plyr-atlas
curl -fsSL https://cdn.plyr.io/static/demo/thumbs/100p.vtt -o /tmp/plyr-atlas/100p.vtt
curl -fsSL 'https://cdn.plyr.io/static/demo/thumbs/100p-0000[1-4].jpg' -o '/tmp/plyr-atlas/100p-0000#1.jpg'
(cd /tmp/plyr-atlas && sha256sum -c -) < evidence/plyr.sha256
python3 atlas_audit.py /tmp/plyr-atlas/100p.vtt --end 03:03.126
python3 evidence/verify_plyr_pixels.py /tmp/plyr-atlas
~~~

项目 20261201-fen-781d-P07，目录 vtt-spritesheet--fen--p07，负责人 /root/p07。登记的重点是时间、媒体片段与物理图集的交叉核对。核心难点为多层目录下的 URI、非零时间原点及图像边缘；验收包括真实播放器资源、故障夹具、路径边界、JSON 保存重读与 CLI 退出码。[阶段记录](STAGES.md)

## 交付核对

已复验版本 `3e6d213f2c29`。可在本目录运行 `python3 atlas_audit.py examples/ready.vtt --end 00:10.000`。[最终独立复验](../_lab/batches/20261201-fen-781d/reviews/P07-final.md) · [批次记录](../_lab/batches/20261201-fen-781d/report.md)
