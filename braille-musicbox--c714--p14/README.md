# 和声翻页簿 · Four-part Harmony Workbook

为给定的高音旋律与和弦写出低音、男高音和女低音，听四轨 MIDI，逐连接比较可行配法。Python 3.11+，仅需标准库。

```sh
python arrange.py examples/arc.score my-arrangement
python verify_midi.py my-arrangement/arrangement.mid
python -m unittest -v
python spike.py
```

把 `my-arrangement/arrangement.mid` 拖进乐谱软件或 DAW，按轨单听。打开同目录 `workbook.txt`，每一行从低至高列出四个音。例曲第二个和弦把低音降到 E2 的当步代价为 16，改用 E3 当步只需 6，但后者整段最低代价要高 4 分。可直接打开已生成的 [MIDI](examples/arc/arrangement.mid) 和 [逐连接记录](examples/arc/workbook.txt)。

## 编写练习

每行填「和弦 高音 时值」。如 `Dm/F F4 3/2` 表示 D 小三和弦第一转位，女高音 F4，持续一个半四分音符。根音 A–G 可加 # 或 b；不指定转位时固定根音低音。支持大、小、dim、aug 三和弦及 7、m7、maj7、m7b5。音高采用科学音高记号，C4 为中央 C。结果统一用升号显示。开头可写 `tempo 84`，默认 88，范围 20–300。每事件时值最多 64 拍且须能用 480 PPQN 整数表示，每曲最多 256 个事件。空行和以 # 开头的注释行允许。目标目录须使用新名称。

## 如何读分

四个声部强制严格从低至高，低音 E2–C4、男高音 C3–G4、女低音 G3–D5、女高音 C4–A5。上三部相邻距离至多八度。每个和弦必须包含所有和弦音，高音及低音受输入约束。若无解会指出事件。

每个声部一次移动的半音数计入代价；低音超过 7 半音、其他声部超过 4 半音额外加 6 分。任意两部同向移动且前后均为纯五度或其复音程，或前后均为八度及其复音程，加 36 分。三和弦重复非根音加 2 分。总分最小为优；同分按从低到高的 MIDI 音高元组排序。倒序动态规划求整段最低代价。在保留既有前缀的条件下，记录展示本行最多两个备选及改选后重新优化余段的总分。

适用于同节奏的和弦音练习。未建模调性、经过音、倾向音解决、声部重叠、连续反向纯音程或同音异名的音程拼写。分数只评价上述约定。试听与人工判断仍有价值。

[需求与参照](docs/design.md) · [迭代记录](docs/iterations.md) · [MIDI 回读](evidence/midi-readback.txt)
