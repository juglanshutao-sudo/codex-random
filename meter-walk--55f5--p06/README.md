# MeterWalk · 乐谱时值校对台

<!-- batch-55f5-release -->
**V3 已验收。** 公开 OpenScore 乐谱及 LilyPond 03c 通过重放，三组 divisions 变化后两小节均为 4 个四分音符。[已复验源码 fc6b68a](https://github.com/juglanshutao-sudo/codex-random/tree/fc6b68aae029084acef3125a3d9943d780fe92a2/meter-walk--55f5--p06) · [deskqa 审查](../_lab/batches/20261201-55f5acddbf/reviews/P06-deskqa.md) · [批次交付报告](../_lab/batches/20261201-55f5acddbf/report.md)
<!-- /batch-55f5-release -->

把 MusicXML 或 MXL 导出的谱面交给编辑校对。每行对应一个乐器的一个小节，列出标称时长、实际最远位置与最后的 XML 游标。时间线定位到原谱的 part id、小节标签、声部、谱表与 XML 子元素序号。所有位置均以小节左边线为零、四分音符为 1q，分数精确保留。工具只读输入，可在无网络环境运行。

## 一次校对

在此目录使用 Python 3.10+。仓库内有完整公开乐曲以及带有已知缺陷的自制校样。

```bash
python3 meterwalk.py fixtures/volkslied.mxl
python3 meterwalk.py fixtures/volkslied.mxl --part P2 --measure 2 --timeline
python3 meterwalk.py fixtures/desk.musicxml --measure 3 --timeline
python3 meterwalk.py fixtures/desk.musicxml --json --timeline --fail-on never
python3 meterwalk.py fixtures/divisions.musicxml --timeline
python3 -B -m unittest -v
```

第三条命令按设计返回 1。3+2/8 小节容纳 5/2q，校样中的休止持续 3q。结果将越界定位为 P1、小节 3、声部 1、子元素 1、5/2q 位置。回到记谱编辑器确认长度与原稿一致后，再导出并复查。用 `--part` 和 `--measure` 可以只看待查小节。选中的重复标签均列出，并显示乐器内的物理顺序。JSON 使用字符串传递精确分数。默认退出码 0 表示选区无错误，1 表示触发阈值，2 表示输入或选区无法处理。`--fail-on review` 同时拦截待查项，`--fail-on never` 用于保留完整缺陷报告。

## 编辑依据

2024 年 5–6 月，MuseScore 的用户与维护者为勃拉姆斯第四交响曲片段中的额外休止，检查了中提琴第 86 小节的 divisions、时值、backup 与多种导入器的结果。讨论显示重新打开谱面可能产生新的记谱解释。由此推断，保留原始编码的游标证据能帮助定位需要人工查看的段落。这里测得的改进是可定位性：校样的错误可指到精确 5/2q 与一个 XML 子元素。未开展用户用时研究。[MuseScore issue 22857](https://github.com/musescore/MuseScore/issues/22857)

| 实际查阅的参照 | 从参照观察到的行为 | 本项目的覆盖边界 |
|---|---|---|
| [W3C MusicXML 4.0 教程](https://www.w3.org/2021/06/musicxml40/tutorial/midi-compatible-part/) 与[和弦定义](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/chord/) | 单曲可用整小节图层或局部 backup 表示，同一和弦的短音可早于锚音结束。 | 能回放和弦、局部回退和空移。尚未校验所有 XSD 属性或版面。 |
| [LilyPond 2.26 回归谱集](https://lilypond.org/doc/v2.26/input/regression/musicxml/collated-files.html) | 03c 的两小节分别在 2q 处从 1 改为 8、从 8 改为 38 divisions/q。43h 在多个谱表间分配同一声部的和弦。 | 实跑 03c 两小节均为 4q；按 voice 聚合并保留 staff。独立谱表拍号暂以输入诊断结束。 |
| [OpenScore Lieder](https://github.com/OpenScore/Lieder) 的 [Volkslied](https://musescore.com/openscore-lieder-corpus/scores/5001925) | 实际 MXL 含两个乐器各九小节。6/8 首尾分别 1/2q 和 5/2q，首小节无 implicit 标志。 | 保留两个待复核边界。尚未解析反复路线或歌词。 |
| [MuseScore 个案](https://github.com/musescore/MuseScore/issues/22857) | 讨论把导入后的额外休止追溯到单个声部、连音组和 divisions 的精确整数。 | 输出文件所写的 duration、声部、位置。记谱连音符的外观与排版由编辑器校对。 |

## 读懂诊断

一个乐器只有一根 XML 游标。普通音和休止推进游标，和弦音从锚音起点开始，装饰音占零时。backup 使游标回退。forward 移动游标，带 voice 的 forward 计为该声部的显式空移。和弦共用 voice、可跨 staff。占用时长取音符、休止和带声部的空移区间的并。声部 2 可以从小节中段进入，因此声部内空档是信息项。未出现的声部不生成虚构休止。小节实际时长取最远位置，最后写入的声部可以提前结束。

普通内小节欠时、越界、越过左边线、孤立和弦及非和弦声部重叠产生错误。implicit 短小节给出提示，未标记的首尾短小节需复核。senza-misura 保留事件与时长，跳过标称比较。未声明拍号给出待查项。支持加法拍号与 beats/beat-type 复合组，支持跨小节变拍与 divisions 改变。小节内变拍的容积交由编辑复核。支持 partwise 结构。各谱表使用独立拍号时给出位置并结束所选乐器的分析。按书写顺序读取，不展开反复。声部编号缺省归入 1。每个 XML 成员解压上限 32 MiB，MXL 从容器清单读取首个主谱件。

## 查小节中途变化的 divisions

在 `fixtures/divisions.musicxml` 中，第一小节的三个区间从 0、1、3/2q 起分别使用 2、6、4 divisions/q。第一声部走到 3q，连续三次 backup 按 4、6、2 的单位退到 0。第二声部穿过同一组边界，邻近变化点的和弦音继承其锚音起点的单位。小节最后把游标退到 0，下一小节继承乐谱时间最右端的 4 divisions/q。`--timeline` 给出单位变化表、每个事件的 duration 原始单位数及换算用的 divisions；在 JSON 中可读 `division_map` 与事件的 `duration_units`、`divisions`。

`fixtures/divisions-late.musicxml` 将 1q 处的变化写在第二声部。第一声部中已经写出的第二个音占 6/6 = 1q。工具先按编码的时值数建立候选变化位置，再逐项核对实际游标。持续音允许从变化点上方跨过。若持续音影响候选位置，工具尝试按已到达的乐谱位置依次放置声明。两种解读均无法核对的文件将返回 2，并指明小节及冲突位置。该方法仍可能拒绝同时含有回溯声明和跨多个变化点的持续音的复杂编码。

backup 和 forward 都可以从变化点出发或正好抵达变化点。单次移动跨过变化点时，下一事件的位置缺乏可靠依据，命令返回 2，指出方向、源子元素、出发位置和变化点。应把移动拆在边界上再校对。这个约束施加在游标移动上；普通音的时值采用起音位置的 divisions。[MusicXML attributes](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/attributes/) · [backup](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/backup/) · [forward](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/forward/)

## 来源、校验与负责人

负责设计及实现的是本批次 P06，项目 ID 为 `20261201-55f5acddbf-P06`。原创实现、测试、校样和文档采 MIT 许可。压缩文件为 Louise Reichardt《12 Gesänge》第 7 首 Volkslied，OpenScore Lieder Corpus (CC0 1.0)，保留原始文件与内嵌署名。文件由 MuseScore 4.5.2 于 2025-09-03 编码，SHA-256 为 `f092304c0deee87556cd4d1c56635e931b41606fc6e38edb00a7815b75e1744c`。[固定版本下载](https://raw.githubusercontent.com/OpenScore/Lieder/38c5db510224d9facdc4b08d741fc788cfb58ea8/scores/Reichardt%2C_Louise/12_Ges%C3%A4nge/07_Volkslied/lc5001925.mxl) · [OpenScore 作品授权介绍](https://fourscoreandmore.org/openscore/) · [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)

运行 `python3 evidence/v0.py` 重放手算探针。验证用例比较准确的游标序列、实际和弦终点、声部间隙、公开版每个小节的时值、CLI 输出与退出策略。具体阶段记录见 [evidence/stages.md](evidence/stages.md)。
