# 角色排练分本 · Cue Parts

给戏剧教师和排练助理的离线工具。输入带角色标记的 TEI P5 剧本，生成一份演员可以直接拿去排练的个人本。完整台词保留诗行和动作，每次出声前给出本场上一位说话者的尾词。遇到重复接词，演员可以翻到附录核对原剧位置。

打开原创短剧《The Last Ferry》的 [Inès 分本](evidence/demo/part.html)、[三页打印样张](evidence/print/part.pdf) 或 [接词与出处数据](evidence/demo/cues.json)。PDF 为实测 Chromium 输出。项目与演示无需在线服务。

## 从剧本到演员手中

运行环境为 Python 3.10+；实测 Python 3.12.14。主程序只用标准库。进入本项目目录执行：

```sh
python cueparts.py cast examples/quay.xml
python cueparts.py build examples/quay.xml --role ines --cue 3 --out ines-part
python cueparts.py build examples/quay.xml --role ines --role jean-luc --out double-part
```

第一条列出可选角色。第二条创建新目录，得到自包含的 `part.html` 和 `cues.json`。向演员发送 HTML 或用页面上的 **Print / Save PDF** 输出 PDF。第三条适用于一人分饰多角，所选角色的台词按剧本顺序合并，共同发言只印一次。已有输出路径会触发错误，重新导出时请选择新目录。父目录须存在。

排第一场时，Inès 从开场开始。听见 “hold the light” 要辨别出处：Watch 在 `q02` 和 `q04` 两次以相同三词收尾，Inès 与 Jean-Luc 的合说 `q06` 接在 `q04` 后。中间另有无声递钥匙和绳索拉紧两个动作。点击 **Repeated cue details** 可查相似位置，点击附录中的场次与发言编号返回原卡。打印时每个新场另起一页。

## 输入与输出契约

- 输入为不超过 16 MiB 的 UTF-8 TEI XML，根须为 TEI 命名空间下的 `TEI`，演出顺序来自 `text/body`。接受 `div` 和 `div1…div7` 的嵌套，标题组合 `type`、`n` 和 `head`。每个连续的最内层 division 区段独立计算接词；未划分时整个 body 作为一场。采用其他分场方式时应先转为该结构。
- `sp/@who` 可含多个本地 `#id`。按 ID 选角，显示名来自人物表、角色表或发言标签。`who` 缺省的发言仍可提供接词；要分给演员应补上角色引用。原文有 `xml:id` 时直接显示；缺失时给出连续区段号和场内发言序号，序号包括无声发言。
- 解析 `p`、`ab`、`lg`、`l`、`lb`、嵌套排版和行内动作。`speaker`、`stage`、`note` 和页眉页脚 `fw` 不进入所听台词。保留所选发言内所有动作，以及上一发声结束后、该发言前的动作。已在上一张卡展示的动作不重复。工具按舞台顺序取上下文，不推断动作是写给谁的。
- `--cue 1…32` 指结尾单位数。拉丁等字母组成词，内部连字符和撇号保留，汉字逐字计算，尾词太少则用整段。比较时忽略大小写和词间标点，对规范等价字符及常见连字符、撇号做归一化。输出保留原词形和结束标点。没有实现泰文、日文等语言的词法分割。
- 同场比较所有真实发声的尾部，含没有引出目标角色的发言。不同场的同词不触发。该规则无法识别同音、同义或在发言中段出现的接词。按文档顺序处理发言，不模拟同时发声的时间轴。含异文选择、缺文、外部说话者指针和 DTD 的脚本应先生成演出定本。请在排印前核对裁剪、走位及导演指令。
- JSON 按 `scenes[].parts[]` 顺序记录条目。`cue` 的空值表示本区段开场，`also_at` 为同场其他命中，`directions` 为接词后的动作，`lines` 分行区分 `text` 和 `stage`。标点与换行用于排练阅读，原始缩进和字体不属于保真目标。

## 需求依据与参照

| 参照 | 可核查的实际使用方式 | 本项目的取舍与差距 |
|---|---|---|
| [Folger Shakespeare Library 演员实践](https://www.folger.edu/blogs/shakespeare-and-beyond/according-to-the-scrip-shakespeares-text-from-cue-scripts-to-promptbooks-and-beyond/) | 作者以 Juliet 身份描述了等候上一句末尾三个词的经历，文中提供了演员台词节选。 | 默认三词，并列出相似收尾的原句出处。分本同时显示说话人，适合排练助理核对。 |
| [Shakespeare Birthplace Trust 课堂练习，第 1 页](https://media.shakespeare.org.uk/documents/Rehearsing_in_Shakespeares_Theatre_-_Cue_Scripts_final.pdf) | 教师给两人分别发角色台词，学生用伙伴台词的最后几个词接话，另附动作说明。 | 可分发 HTML/PDF，也可合并一人多角。教师仍负责分组、执导和选择演出定本。 |
| [TEI Consortium · Performance Texts §7.2.2–7.2.4](https://tei-c.org/release/doc/tei-p5-doc/en/html/DR.html) | 指南区分说话人标签和身份引用，提供两个角色同说一句的实例。 | 多个本地引用可唤起同一张卡，保留诗行和行内动作；外部角色引用、同步时间轴和异文校勘不在支持范围内。 |

以上材料验证了排练方式和编码需求。项目没有开展演员可用性研究，也未评估排练成效。参考材料未复制进源代码及分本。

## 排版选择

比较过四种组织方式：单场一页的纸质分本便于桌上排练和铅笔标记；左右双栏对照便于校对却挤压手机行宽；逐句提示卡便于背词但隐藏前后动作；事件时间线适合导演追踪全剧却与演员个人本目的不符。采用纸质分本，窄屏将提示标签移到词句上方。接词使用斜体，演员台词靠竖线识别，所有含义可在黑白纸上阅读。浏览器按钮可用系统键盘操作。实现参考了批次的 Designer 方法笔记，未安装其 CLI。

## 复现与验收

```sh
python tests/v0_probe.py
python -m unittest discover -s tests -v
python cueparts.py build examples/quay.xml --role ines --out fresh-part
```

复查打印、手机布局和附录往返需要 Playwright Python 1.62.0、Chromium 及 Poppler 的 `pdftotext`。安装 Playwright 后使用系统 Chromium 或显式指定可执行文件。

```sh
python tests/print_check.py fresh-part/part.html verify-print --chromium /usr/bin/chromium
```

V0 的[判据](evidence/V0-plan.md)和[原始观测](evidence/v0-observation.json)记录了场界、歧义、动作、多人、诗行的决定性反例。V1 的 [10 个测试](evidence/test-v1.txt)覆盖 Unicode、短接词、转义、重复选择、已有输出保护及无效输入。[排印验证](evidence/print-v1.json)实际点击附录往返与打印按钮，检查 390/320 像素下无横向溢出，调用 PDF 渲染并逐页提取文字核对三个区段。样例截图为 [桌面](evidence/print/desktop.png) 和 [手机](evidence/print/mobile.png)。[阶段记录](evidence/stages.md)区分作者验证及独立评审进度。

入口为 `cueparts.py`，模型在 `part_model.py`，排版在 `layout.css`。原作和源码采用 [MIT 许可证](LICENSE)。负责人为批次 20261202-c7a91 的 P07。

### 在场内自动加长易混的接词

```sh
python cueparts.py build examples/quay.xml --role ines --cue 2 --extend-cues 12 --out long-cues
```

从两单位接词开始，只有发生同场重复才向前多取一个词，直到指向唯一发言或达到上限。汉字各计一单位。完整台词仍重复时继续列出来源供演员核对。示例中的 “the light.” 延长为 “offshore, hold the light.”，演员可听见两次相似接词之间的区别。[实际排练本](evidence/extended/part.html) · [独立评审](reviews/review_tools.md)

[最终独立复验与首轮问题记录](reviews/README.md)
