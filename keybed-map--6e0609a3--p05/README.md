# Keybed Map · SFZ 采样区审计

采样乐器作者改完力度分层后，可以先查某个音为什么没有候选区，再看某次重击会同时命中哪些采样。工具读取 SFZ 文本，用音符、原始按键力度及给定的演奏条件推导区域选择。每个候选区都可以追溯到文件、标头行、具体操作码和继承层级。

## 试一遍

在本目录使用 Python 3.10 或更高版本，无需安装依赖。原创示例有 9 个区域，使用内建波形指定采样源，包含力度断点、有意的泛音叠层、轮奏、踏板共鸣和释放声。

```sh
python keybed.py audit examples/forge-bells.sfz --keys C4..B5
python keybed.py probe examples/forge-bells.sfz D4 72
python keybed.py probe examples/forge-bells.sfz F4 100
python keybed.py probe examples/forge-bells.sfz C5 82 --strike 2 --cc 64=127
python keybed.py probe examples/forge-bells.sfz D4 72 --event release
```

第一条命令检查 24 个键的 3,048 个键/力度组合。D4 的力度 71 属于软击区，72 至 127 没有 attack 区，共 56 个空点。F4 的力度 100 同时命中第 4 区和第 5 区，后者在映射中上移一个八度并衰减 15 dB，是作者有意添加的泛音。只查询 release 时，D4、力度 72 命中第 9 区。第二个八度的两组轮奏在未知计数下均列为可能，给定第二击且 CC64 为 127 时同时选中第 7 区和踏板共鸣的第 8 区。[完整示例输出](evidence/v1-audit.txt)

## 给流水线使用

```sh
python keybed.py audit instrument.sfz --keys A0..C8 --format csv > coverage.csv
python keybed.py probe instrument.sfz 60 90 --format json > note.json
python -B -m unittest discover -s tests -v
```

CSV 每行是一个闭区间矩形。按照 `key_min,key_max,velocity_min,velocity_max` 展开即可还原指定域的每一个点，`definite`、`possible` 是空格分隔的区域编号。JSON 同时包含运行条件、面积计数、矩形、采样名和继承后参数的来源。默认审计 MIDI 0–127 与力度 1–127，可用 `--velocities 40..90` 缩小范围。音名约定 C4=60，建议跨宿主使用 MIDI 编号。输入错误写入标准错误并返回 2，完成分析返回 0，空区也能正常导出。

| 状态 | 如何解读 |
| --- | --- |
| `gap` | 当前事件、范围和已给条件下无候选区 |
| `single` | 确定命中一个区，仍可能有 `possible` 列中的条件层 |
| `layer` | 同时确定命中至少两个区，可用 probe 定位叠层意图 |
| `conditional` | 有候选区，需要更多状态才能确定每个候选是否参与 |

`conditional` 不等于漏音。未指定轮奏位置时，即使全部位置均已覆盖，也会保留各个候选。多个待定区之间可能互斥。确定性只涉及映射选择，实际响度还取决于音源、包络、混音和采样器实现。

## 支持的 SFZ 语义

- 覆盖 `global → master → group → region`。同级标头替换本级及下级字段，新 region 继承上级有效值。同级后写生效。`key` 在当前位置同时设置 `lokey/hikey/pitch_keycenter`。
- 支持单行多个标头或操作码、跨行连续操作码、带空格的未引号采样名、UTF-8 BOM 和 `//` 注释。`<control> default_path` 可解析，展示 SFZ 原文的采样名，不做磁盘文件匹配。
- `lovel/hivel` 和通常的键区包含两个端点。`key=-1` 无可按的键。支持 attack、first、legato 和两个独立的声明类别 release/release_key，用 `--phrase first|legato` 给出乐句状态。release 查询的力度取之前按键的力度值。释放查询按操作码分类，不模拟踏板释放次序。
- `--cc 1=64 --cc 64=127` 为普通 MIDI CC 设值，`loccN/hiccN` 使用闭区间。`--rand 0.5` 使用左闭右开阈值。`--strike N` 表示**假设**各区从相同起点数到第 N 次候选触发，不重建各区实际演奏历史。
- 对音量、声像、音高及部分包络参数，只记录原值及来源。支持范围见 [字段清单](sfzmap.py)。其余区域字段一律保留为未判定条件，即使给足已知控制值，也不会提升成确定区。遇到未支持标头、其他预处理、缺采样、反向范围等会中止并给出位置。
- 审计支持 UTF-8 SFZ 与相对路径引入的多文件映射；不渲染音频，不读取宿主 MIDI 状态，不测量是否听得见。默认保留采样源名，即使文件缺失仍能检查映射。原始键和力度范围在 JSON 中可查。

## 依据与对标

1. SFZ Format 的组和主层级说明、key 别名、力度边界、随机阈值与轮奏计数定义用于建立微型反例。文档特别指出不规则轮奏可能有无声的步骤。检查方式为在线阅读教程与参数页。[继承](https://sfzformat.com/headers/group/) · [主层级](https://sfzformat.com/headers/master/) · [key](https://sfzformat.com/opcodes/key/) · [力度](https://sfzformat.com/opcodes/lovel/) · [轮奏](https://sfzformat.com/opcodes/seq_position/) · [随机阈值](https://sfzformat.com/opcodes/lorand/)
2. sfizz 引擎文档区分区域的触发条件和声音处理，其支持表按方言登记功能。本项目用显式支持表与未判定条件暴露局限。在线查阅了文档，本次验证没有调用 sfizz 作音频比对。[引擎结构](https://www.sfz.tools/sfizz/engine_description/) · [支持表](https://sfz.tools/sfizz/development/status/)
3. Maestro Concert Grand 的作者说明明确邀请乐器用户编辑五层持续音和四层释放声的力度范围；文本还记载了持续踏板参与时的 release 设置修正。这支持可定位的力度边界与释放声审计作为实际维护流程。阅读了真实乐器项目的 Usage Tips 和更新记录。[乐器维护说明](https://github.com/sfzinstruments/MatsHelgesson.MaestroConcertGrandPiano)
4. Salamander Grand Piano 的映射将自然和重调音色、释放与踏板声分离，并通过 include 组装。在线查看了公开映射与作者说明，作为多文件工作流参照。随项目交付的 Forge Bells 由本项目编写，无第三方音频或映射复用。[映射源文件](https://github.com/sfzinstruments/SalamanderGrandPiano/blob/master/Salamander%20Grand%20Piano%20V3.sfz) · [作者说明](https://github.com/sfzinstruments/SalamanderGrandPiano)

[阶段与原始验证记录](STAGES.md)

## 追溯多文件乐器

从总谱运行 `python3 keybed.py probe examples/modular/bells.sfz C4 63`。输出分别定位总谱中的 key、分层文件中的 hivel 与嵌套文件中的 sample。改成力度 64 后，音符选择另一份分层文件。每行可放一个 `#include "相对路径"`，以当前声明文件为起点。引入前后的 SFZ 层级连续。循环、缺失文件和超过 64 层的嵌套会显示引入位置。仅载入可信本地映射，可引用上级目录。[多文件实测](evidence/v3-include.txt)

[独立初审、修正及冻结版本复验](docs/reviews/README.md)
