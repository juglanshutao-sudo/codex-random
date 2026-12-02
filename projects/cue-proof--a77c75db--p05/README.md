# 字幕时码校样 · Cue Proof

录播字幕交付前，用 Cue Proof 找出时间行里的问题，预览每处标点修复，再导出一个可比对的新副本。它保留原来的台词、行号、说话人、摆放位置和编辑备注。它适合手上有 UTF-8 WebVTT 文件的编辑，也可以在发布流水线里检查提交。

## 用一份双人字幕试用

安装 Python 3.9 或更新版本，打开本目录。运行时仅需 Python 标准库。下面的完整演示将临时创建副本，与已知正确的原稿逐字节比对，然后检查第二次审查是否还会建议修改。

```sh
python3 verify_demo.py
```

示例中两个人的讲述从第 3 秒开始有一秒交叠，各自有独立的屏幕位置。源文件的两个时间行含 SRT 风格的逗号或缺失的箭头空白。实测第 9、13 行得到修复，副本与原稿的 203 个字节完全一致。[实际演示输出](evidence/demo.txt)

## 审校自己的字幕

在下列命令中替换输入文件名，输出路径取一个尚未存在的文件名。

```sh
python3 cueproof.py check examples/edit-export.vtt
python3 cueproof.py plan examples/edit-export.vtt -o review.json
python3 -m json.tool review.json
python3 cueproof.py apply examples/edit-export.vtt review.json -o approved.vtt
python3 cueproof.py check approved.vtt
```

1. `check` 输出从 1 开始的原文件行号、问题代码和 cue ID。首条命令在示例上预期退出 1。加 `--json` 可获取结构化诊断。
2. `plan` 列出每行的 `before`、`after` 和输入 SHA-256。省略 `-o` 就打印计划。对照实际建议决定要采用哪些行。[样例的完整计划](evidence/review.json)
3. `apply` 校验源文件内容和计划，再写新副本。要只批准第 9 行，在命令末尾加 `--line 9`；可多次指定。源文件或计划有变化时须重新生成计划。
4. 再次运行 `check` 查看手工问题。写出副本成功表示已应用选定标点修复。听音核对时长和台词仍是编辑的步骤。

| 判定 | 处理 |
| --- | --- |
| 分隔毫秒的 ASCII 逗号，或 `-->` 前后缺少空白 | 时间字段位数及分秒范围可确定时提出修复。保留已有空格、制表符和尾部设置。 |
| 开始时间倒退，结束早于或等于开始，或时间字段无法解析 | 报告行号并交给编辑决定。标点修复不会移动时间。 |
| 时间行或正文中的块分隔异常 | 提示检查空行。正文与注释保持原样。 |
| 同屏对话重叠 | 默认允许。启用 `check --single-lane` 可标出单轨交付中需要审阅的区间。每条后起字幕最多给出一个冲突对象；区间首尾相接可通过。 |
| 输入编码/文件头错误、计划过期、输出路径已占用 | 打印错误并以状态 2 退出。计划和字幕副本通过同目录临时文件及排他硬链接发布。输出文件系统需支持硬链接。 |

`check` 的退出状态为 0（当前规则通过）、1（存在诊断，包括主动启用的单轨提示）、2（命令或输入错误）。`plan` 和 `apply` 成功返回 0。所有命令都可加 `--help`。

## 需求与取舍

调研于 2026-12-01。W3C WAI 的字幕制作指南描述了时间戳编制、自动转录编辑、同步和定位的实际工作。WAI 还给出含说话人标签的 WebVTT 样例。Cue Proof 处理其中可从文件本身确定的时码规则。两个说话人的结束时间可以交错，开始时间则须保持非递减，单条字幕的时长必须为正。[WAI 字幕制作指南](https://www.w3.org/WAI/media/av/captions/#skills-and-tools) · [WebVTT 候选推荐草案 §4.1](https://www.w3.org/TR/webvtt1/#webvtt-cue-timings)

| 实际阅读的参照 | 参照提供的能力 | 本项目的取舍与差距 |
| --- | --- | --- |
| [W3C webvtt.js](https://github.com/w3c/webvtt.js#api) | 将 WebVTT 读成语法树，提供解析和序列化接口 | Cue Proof 只识别时间行和块边界，输出原文可审核的修改。完整语法、呈现和字符实体解释可交给通用解析器。 |
| [webvtt-py 使用手册](https://webvtt-py.readthedocs.io/en/latest/usage.html) | 区分字幕显示文本与原始标签，支持时间区间查询和裁剪 | 本工具的交付单位是原始字节和行号。跨格式转换与裁剪属于该类通用库的用途。 |
| [FFmpeg WebVTT 文档](https://www.ffmpeg.org/ffmpeg-formats.html#webvtt) | 读取 WebVTT 流，包括 HLS 时间映射 | 本机用 FFmpeg 7.1.5 默认转码双人字幕后，时间和台词保留，NOTE、STYLE、ID、位置和说话人标记从导出中消失。直接替换时间行可以保住编辑备注。[实际输出](evidence/v0-roundtrip.txt) |

## 验收与范围

```sh
python3 -B -m unittest discover -s tests -v
python3 -B verify_demo.py
```

覆盖三种换行、BOM、末尾无换行、Unicode、多行说话人、NOTE/STYLE/REGION、HLS 头、重复应用、新旧计划不匹配、已有输出、非法分秒和非相邻重叠。实现将文件完整装入内存。每个块的时间行会被识别，正文中的时间标签、CSS、区域设置、标签闭合、语速和声画对齐由其他审校步骤负责。在本机实测过 Linux；其他平台的文件发布依赖本地硬链接支持。[版本演进与复验](evidence/iterations.md)

本目录的程序、测试和对话样例为本项目原创，按 MIT 许可证提供。外部规范、文档和 FFmpeg 仅作参照，均未随程序分发。FFmpeg 是可选的对照实验依赖。[许可](LICENSE)

当 NOTE、NOTE 加文字、STYLE 或 REGION 后接合法时码行时，可用作字幕标识。NOTE 后若为似是而非的时码示例，校样会提示手工判定，并保护原始备注字节。

[独立审查、修订及可复现的验收记录](reviews/README.md)
