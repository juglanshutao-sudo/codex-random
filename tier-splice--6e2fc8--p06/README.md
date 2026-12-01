# 语料移轴 · Tier Splice

把若干份 ELAN 转写中的选段放到一条新的毫秒时间轴上。转写、译文、词和词注使用原层名，产出的 EAF 可以继续用于标注。每个标注 ID 和时槽均可追溯到源文件、片段与裁切边界。

## 跑一次码头田野笔记选段

下载整个项目目录。使用 Python 3.10 或更新版本，从该目录运行下列命令。

```sh
python splice.py examples/harbour.json harbour-result
python verify.py
```

打开 `harbour-result/merged.eaf` 查看五层、16 条标注。转写层中的“雾散了，红浮标露出来了。”原在 800–2500 ms，裁切后占新轴的 0–1200 ms。英文整句译文仍关联该句，“雾散了”的计时词边界变为 0–300 ms。相隔 200 ms 后，第二段从 1400 ms 开始。时间两端的文字按原样保留，制作试听材料时可根据实际听到的内容修改。样本是原创的模拟田野条目。

[示例编辑单](examples/harbour.json) · [已经合并的 EAF](evidence/example/merged.eaf) · [完整来源对照](evidence/example/mapping.json)

## 写自己的编辑单

```json
{
  "segments": [
    {"id": "opening", "source": "session.eaf", "in": 12000, "out": 15000, "at": 0},
    {"id": "answer", "source": "next.eaf", "in": 8200, "out": 9600, "at": 3200}
  ]
}
```

`source` 以编辑单所在目录为基准。`id` 在编辑单内唯一，同一文件可用不同的片段 ID 多次剪取。`in`、`out`、`at` 均为非负整数毫秒。`[in, out)` 表示包含左端、排除右端，`at` 是该选段在目标轴的起点。区间可以留白。独立层可以同时发声，单个可计时层内的标注应互不重叠。

`mapping.json` 的 `segments` 给出源文件 SHA-256 及原媒体链接；`annotations` 给出源/目标 ID、区间和父 ID；`time_slots` 把每个目标边界与原时槽关联。`clipped: true` 标记裁切产生的新边界。相同毫秒上的独立边界使用各自的 ID，便于继续编辑。新文件的媒体栏为空。在 ELAN 中打开合并文件并链接已经按编辑单拼好的媒体。源文件保留原状。

## 冲突与输入范围

```sh
python splice.py examples/overlap.json harbour-conflict
```

若退出码为 2，读取输出目录的 `conflicts.json`。示例将 `slipway-answer` 放在 700 ms，造成两份 `speech/a3` 在 700–1200 ms 相交。把第二段的 `at` 改为 1200 或更大，另给一个新的输出目录，再次运行。输出目录的上一级须存在。目录已存在时保留其中的所有文件并从标准错误回报原因。[冲突实例](evidence/conflict/conflicts.json)

支持 EAF 2.8 和 3.0 的整毫秒定时根层、Included_In 与 Symbolic_Association。Included_In 依据源窗口归属父标注，允许间隙；符号关联随其父条目保留，包括链式父引用。不同文件中同名层与类型的属性必须一致。文件内 ID 重复、缺失时槽、错误归属、层定义冲突、无法处理的层或元数据都会产生错误报告。时槽无值、Time_Subdivision、Symbolic_Subdivision 和外部词汇表超出当前支持范围。

[项目设计与公开需求](docs/design.md) · [验证及迭代记录](docs/iterations.md)
