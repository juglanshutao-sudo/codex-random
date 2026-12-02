# 补帧交接单 · FrameHold

## 需求证据

一位 Blender 动画作者先渲染重点区段，另一些片段每三帧取一张，在合成时希望帧 1、3、5 仍占五个时间位置，并能识别待补渲帧。提问和回复已于 2026-12-01 查阅。这个案例直接支持时间位置与缺口清单的价值。将前一张图临时保持到下一张、允许剪辑指定另一张供图，是本项目针对审片交接提出的可选处理。不能据此声称有人采用了本工具。[实际提问](https://blender.stackexchange.com/questions/75122/rendering-only-missing-frames-on-animation)

## 参照及独立用途

| 参照与实际查看位置 | 可核实的能力 | 本次取舍与比较方式 |
| --- | --- | --- |
| Adobe After Effects，Preparing and importing still images 的序列导入段落（查阅文档）[原文](https://helpx.adobe.com/after-effects/desktop/import-files/import-still-images/preparing-importing-still-images.html) | 缺号可触发占位，另有强制字母排序选项 | 通过显式首尾号定义时间范围，保留原来的每个下标。用 1、3、5 检查实际输出的长度与原图位置 |
| FFmpeg，image2 demuxer 的 sequence、start_number 选项，以及 img2dec.c 的 find_image_range 调用（查阅文档与源码）[文档](https://ffmpeg.org/ffmpeg-formats.html#image2-1) · [源码](https://github.com/FFmpeg/FFmpeg/blob/master/libavformat/img2dec.c) | 用 printf 占位符读连续编号，从指定起始号搜索 | 输出可由 image2 顺次读取的文件，交接单同时解释每张图的来源；用真实小图像验证序列可读帧数 |
| Fileseq，Usage Guide 中的 padding 与 strictPadding 示例（查阅项目文档）[文档](https://fileseq.readthedocs.io/en/latest/usage.html) | 精确建模文件名前缀、帧域、扩展名，能按固定宽度识别 | 采用单个 %0Nd、固定宽度与显式范围，测试带版本号、多个 pass、错误补零宽度的文件夹 |
| OpenImageIO，oiiotool 的 frame sequences 与 skip-bad-frames（查阅文档）[文档](https://openimageio.readthedocs.io/en/latest/oiiotool.html) | 可对指定帧域进行像素处理，错误默认中断，也能跳过 | 本工具用于补齐时间轴并记录替身帧，完整复制图像字节；以哈希核对可保留文件内部元数据 |

## 承诺、难点与验收方案

合成助理给定一个目录、一条模式及闭区间，审计只报告。需要临时交片时，先导出逐帧计划，明确原图、保持、人工指定三种来源；再对照计划物化到新目录。发现空占位或非普通源文件应给出可行动的错误。交接单应能指出将来需重新渲染的帧。负责人 P05，依赖本地 Python 标准库，FFmpeg 是额外验收工具。

1. 同一目录内版本号、渲染 pass、填充宽度容易串帧，以显式模式限定帧号的位置，单独检查同名异宽与无文件的情况。边界缺号不能从目录自行推断，所以用户提供起止帧。区间开头没有前帧时需指定供图。
2. 计划与物化可能相隔很久。检查源集合及文件摘要，供帧变更则中断；写新目录、拒用既有目标，避免把过时字节送去审片。用修改、增加、删除源帧、已有输出、失败回滚测试验证。

验收样本用互异可读图像 1001 和 1004。审计应报 1002–1003；保持方案输出 4 帧，来源为 1001,1001,1001,1004；为 1003 指定 1004 后首尾与总长保持一致，逐图哈希分别对应两份原图。首帧缺失必须要求指定供图。回读清单，复核原目录文件名和字节。若有 FFmpeg，可通过 image2 实读离散图像，比较输出帧数。

范围限定为本机单目录、非负整数帧、固定宽度、同一渲染层的镜头。文件名、空文件及摘要均可检查；图像坏块、镜头运动、色彩一致性与艺术上应选择哪张供图需要专业工具或人工判断。复制会占用完整序列的磁盘空间，预览与母版必须保持可识别的边界。
