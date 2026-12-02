# 和弦注记员

给整理数字乐谱的标注者。把一段乐谱的拍位和音符送入从自己示例学习的模型，就能按格查看和弦候选、跨格延音、上下文改变的判断，并把改签理由随时间表保留。

```bash
python3 notary.py show evidence/review.json --segment 6
```

第 6 格的低音 B 与 D、F 组成减三和弦。本地证据最偏向 D:min，整句路径却选中 G:maj（该标签的后验约 0.635）。保存的当前标签是 B:dim；展开行中可找到三枚音符编号、原始音高、各自在这一格内的持续拍数与修改记录。

## 从自己的标注开始

在本目录执行。以下示例写入新建的临时目录；可换成自己的工作目录。先不作修改，用 `show --review` 只看模型建议复核的格子。

```bash
work=$(mktemp -d)
python3 notary.py train data/train.tsv "$work/model.json"
python3 notary.py annotate "$work/model.json" data/draft.json "$work/timeline.json"
python3 notary.py show "$work/timeline.json" --review
python3 notary.py correct "$work/timeline.json" 6 B:dim --expect G:maj --reason 'B D F，根音 B'
python3 notary.py show "$work/timeline.json" --segment 6
python3 notary.py export "$work/timeline.json" "$work/annotated.tsv"
```

模型文件存储完整归一化参数。时间表包含模型、乐谱、训练文件的 SHA-256，及每格音符、所有候选、整句路径标签、局部判断和当前人工标签。更正可使用训练集外的任意单行标签；多人依次修改同一文件时可用 `--expect` 检查旧标签。每次改签到本地 JSON 原子替换，UTC 时间与依据附加到历史。TSV 供表格或下游脚本读取，详细历史以 JSON 为准。训练、初次标注和导出均需要新的输出文件名。

## 用表格复核持续音并回填决定

初审举出一格包含 C、E、G、B 的和弦。模型选择 C:maj，边缘概率达到 0.90725466。B 持续一整拍，但两个八度的 C 把 B 的时值占比稀释到 20%，因此原时间表的 `show --review` 没有列出这一格。V2 将训练和载入统一使用同一标签校验；语料中不可见的标签字符会在写入前报出曲名和格号。V3 增加可回填的复核表，可直接用于以前保存的时间表。

```bash
work=$(mktemp -d)
python3 notary.py annotate evidence/model.json data/sevenths.json "$work/timeline.json"
python3 notary.py review-pack evidence/model.json "$work/timeline.json" "$work/pending.tsv"
# 用表格软件打开 pending.tsv，作为 UTF-8 制表符文件保存。
# 需要作出决定的行填写 decision、reason。其余行两栏都留空。
# 示例的现成决定可直接重放。
python3 notary.py apply-review "$work/timeline.json" evidence/sevenths-decisions.tsv
python3 notary.py show "$work/timeline.json" --segment 2
python3 notary.py review-pack evidence/model.json "$work/timeline.json" "$work/audit.tsv" --all
```

对自己的表，回填后运行 `python3 notary.py apply-review "$work/timeline.json" "$work/pending.tsv"`。默认导出尚无人修改且有复核原因的格，`--all` 可逐格抽查或再次复核。表中有原始音符、拍位、全部候选，以及触发新规则的音符编号、MIDI、重叠拍数、格长与音级发射概率。单个音符占本格至少一半、且该音级在模型建议标签下的发射概率低于 0.08 时，增加「持续低频音」提示。原模型的条件概率和标签仍可在表中核对。

填写与当前值相同的标签表示认可模型，仍需给出理由，计作一次复核。可重新排列或删减行。保留机器填写的列与表头。回填会检查乐谱和模型的 SHA-256、格号、当前标签与修改计数。只要一项填好的决定已过期、缺理由或格号重复，整批退出，原时间表保持完整。新进程重开可查 UTC 和修订记录。所有读改写共用目录锁，以原子替换发布。

| 13 格手写挑战中的关键位置 | 人工预设 | 模型 / 新队列结果 |
| --- | --- | --- |
| 第 2 格 B 持续整拍，另有两个 C | C:maj7 | C:maj，0.90725466。B 触发复核，回填改为 C:maj7。 |
| 第 7 格 F 延留 0.75 拍 | C:maj，F 属装饰 | C:maj。F 也触发复核，需人工确认保留标签。 |
| 第 9 格 D 为 0.125 拍邻音 | C:maj | C:maj。短邻音未触发提示。 |
| 第 12 格将同一个 B 改写成四次 0.25 拍起音 | C:maj7 | C:maj，0.90725466。每次起音太短，仍漏过队列；用 `--all` 可以检查。 |

初始时间表 13 格里模型错两格。旧筛选列出 0 格；新队列列出 2 格，其中 1 格需更正，另 1 格需确认。回填样例后仍有 1 格错。这组针对性输入用来分辨提示行为，样本量和设计方式仅支持对这几格的判断。现有证据文件可直接对照。[手写乐谱](data/sevenths.json) · [填写好的两项决定](evidence/sevenths-decisions.tsv) · [回填后的全谱审计](evidence/sevenths-audit.tsv)

### 两种输入

- 训练 TSV 为 UTF-8，列名是 `piece` 和 `chord_sequence`。每行一首，每个空格分隔的格子使用 `C:maj@48,55,64` 这类“标签@MIDI列表”；`N@-` 表示无音。允许重复音级和八度叠置，按给定音符等时处理。各曲重新开始统计转移。可以训练其他标签，无须硬编码三和弦模板。
- 待标乐谱是 UTF-8 JSON。`title` 是曲名，`edges` 是严格递增的切分拍位（单位为四分音符拍），`notes` 由 `[唯一编号, 起拍, 止拍, MIDI整数0至127]` 构成。传入音符必须位于整张时间表内。跨段音符按与每个半开区间的实际重叠拍数入账。输入样本见 [draft.json](data/draft.json)。

## 学习、路径及复核

对每种带标和弦累计十二音级时值，并把每个发声区间归一到三份等效观察。按曲累计首和弦、相邻转移和独立频率，各项加 0.5 平滑。V0 用相同的发射分布和全语料频率逐格选标签。V1 以初始分布、转移概率和加权对数发射似然做 Viterbi 解码。静音直接写 N，并分开两侧路径。前向后向在每段发声序列内计算每格各标签的条件边缘概率。

“路径边缘概率”指给定整段输入后，当前格取路径所选标签的模型概率。局部和序列选择有分歧、区间只有一到两个音级、路径标签后验小于 0.72、或至少四分之一的音级时值落在该标签低频处（发射概率低于 0.08），均触发复核。这些阈值是展示规则，未经过现场校准。训练外标签只能由人输入。高后验也可能出错，概率仅在已学标签间归一。

## 实测与边界

运行 `python3 verify.py` 会重新训练，比较存档、穷举小例的全部 216 条路径校对 Viterbi 与后验，检验跨格切分、静音、无效输入、改签、冲突与新进程重开。运行 `python3 evaluate.py` 获得每格判分和复核原因。运行 `python3 -B verify_review.py` 检查训练拒写、Unicode 往返、离线表格回填、并发改签和旧时间表兼容性。[V2/V3 验证记录](evidence/verification-v3.txt)全程离线。开发与验证使用 Linux、Python 3.12.14 标准库（包括 POSIX 文件锁）、命令行及公开文档检索。

| 整句留出（标签严格相同） | 格数 | V0 独立命中 | V1 序列命中 |
| --- | ---: | ---: | ---: |
| weir | 5 | 4 | 5 |
| night | 5 | 4 | 4 |
| ink，含静音和训练外和弦 | 6 | 5 | 5 |
| 合计 | 16 | 13 | 14 |

night 的第 3 格 C、E 只凭本谱写的和声意图归为 A:min，模型仍给出 C:maj。ink 的第 5 格 B:dim 超出词表。V1 在训练词表内的 14 个发声格中命中 13 个。结果来自 8 条原创训练乐句、3 条整句留出；它衡量这组样本的难点。实际乐谱需用户提供分段，工具目前没有 MIDI 二进制、MuseScore、音频或罗马数字调性分析接口，跨调式与真实乐谱速度/准确率尚未评估。

- [数据来源与音符设计](data/PROVENANCE.md)
- [预先写下的失败预期](evidence/intent.md)、[V0 逐格输出](evidence/v0.tsv)、[V1 逐格输出](evidence/v1.tsv)
- [学到的参数](evidence/model.json)、[含一次人工改签的完整时间表](evidence/review.json)、[独立进程重开记录](evidence/reopened.tsv)、[导出的表格](evidence/annotations.tsv)、[验证终端输出](evidence/verification-v1.txt)

## 实际需求与参照

2026-12-01 查阅以下一手材料，用于确认工作流和比较交付范围。

| 已有作品 | 文档中可查的实践 | 本工具追赶的环节与现有差距 |
| --- | --- | --- |
| [DCML 的 Annotated Beethoven Corpus 使用指南](https://dcmlab.github.io/ABC/introduction) | 以同名音符 TSV 与带谱面位置的和声 TSV 发布分析，提供重生表格与反馈修订的方法。 | 这项持续维护的符号和声标注工作是具体需求来源。时间表通过音符 ID 和拍位连接标签与谱据；尚不能直接读写其 MuseScore 谱和功能和声语法。 |
| [Tony 项目 README](https://github.com/sonic-visualiser/tony) | 用 pYIN 辅助单声部旋律的音高和音符标注，供人进一步检查。 | 借鉴机器先提议、人继续核对的工作流。这里检查和弦候选、记录改签；Tony 能从音频起步并提供可视化操作。 |
| [mir_eval 的和弦评估文档](https://mir-eval.readthedocs.io/latest/api/chord.html) | 用有时间区间的和弦标签、N 表示无和弦，提供多种按和弦成分比较的规则。 | 使用区间与 N，明确报告严格标签命中。完整 Harte 语法、转位约简、分段评估及与 mir_eval 的导入兼容性均未实现。 |

## 许可

此目录的原创代码、说明、自编音符、标注、训练参数与输出样本采用 [MIT 许可](LICENSE)。外部链接为参考资料；本项目未打包其代码或语料。

[独立初审、修正与冻结版本复验](review/README.md)
