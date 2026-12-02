# P03 研究问题、文献、假设与可证伪性独立评审

**裁决：通过本项评审。** 任务 `20261201-8c7d55fa-P03`，项目版本 `V3-author`，审查提交 `651835e631111b36228ecdf9d647b9a7a0a34d45`。独立审查者 `/root/research_question`，2026-12-02 UTC。

## 预注册与运行环境

`git merge-base --is-ancestor 6bcfb106d8a3013bfbf3a4cc79de37940edc3e37 651835e631111b36228ecdf9d647b9a7a0a34d45` 返回 0。`git ls-tree -r` 显示 12 月 1 日 18:20:08 UTC 的注册提交在该项目目录仅含 preregistration.md，注册稿及评审稿中的对象均为 `4504f6d20a25f1adb827885ac0c9fca32cb03352`。审查时以冻结 Git 树列出的每个已跟踪文件的 blob ID 逐项重算二进制内容摘要并复制至临时目录，所有摘要相符。运行目录为独立副本 `/tmp/cedar-question-9apbMn/projects/edit-witness--8c7d55fa--p03`。Linux 6.18.64 x86_64，CPython 3.12.14。

## 问题与文献

Damerau 1964 将单一错字、漏字、多字、换位作为拼写错误类型；Lowrance–Wagner 1975 在相应费用约束下把相邻换位纳入最小编辑费用。Zhao–Sahni 2019 的 Background 明确展示 CA → AC → ABC 并说明受限规则为何要 3 步，原文将该例归于先前来源。论文证实单目标差异，两个候选是否严格交换次序还须比较两个非零分差的符号。作者把现有例子和自己的候选排名见证分别归属。[Damerau](https://doi.org/10.1145/363958.363994) · [Lowrance–Wagner 原文扫描](https://www.lemoda.net/text-fuzzy/lowrance-wagner/lowrance-wagner.pdf) · [Zhao–Sahni 原文](https://doi.org/10.1186/s12859-019-2819-0)

## 可证伪检验和实际读数

运行 `python -B witness.py --input examples/reversal.json --oracle`，查询 ca####fe 中，abc####edf 的 OSA/DL 为 6/4，xxxxx#fe 为 5/5，编辑图返回 4 步及 5 步路径。这是 H3 要求的严格翻转。将 `{"query":"cafe","candidates":["abcedf","xxxxx"]}` 经标准输入送入 `python -B witness.py --input - --oracle`。去掉分隔符时两候选变成 5/4 和 5/5，只能打破平局。后一组为注册后对照，说明局部短路径的简单拼接不足以保证严格翻转。

原始 1,600 对中，DL 与编辑图的距离有 0 处差异，与 OSA 有 12 处差异。651 条单步边全部为 1。六种互异符号排列的 H2 路径都满足 OSA=3、DL=2。探索的 5,600 条候选对中，新增平局 163、打破平局 348、严格翻转 0，另有 3,549 条严格偏好保持、1,540 条平局保持。单错和有限枚举提供可重复的检验；改变排名的存在性由单个注册见证确立。

以下脚本在项目目录用 `python -B -` 执行，直接读取逐行证据。

```python
import csv,collections
from pathlib import Path
p=Path("results")
read=lambda n:list(csv.DictReader((p/n).open()))
ex=read("exhaustive.csv"); one=read("single_edits.csv"); pair=read("panel_pairs.csv")
print(len(ex),sum(r["dl"]!=r["oracle"] for r in ex),sum(r["dl"]!=r["osa"] for r in ex))
print(len(one),sum(r["dl"]!="1" or r["osa"]!="1" for r in one))
print(len(pair),collections.Counter(r["change"] for r in pair))
print([(r["separators"],r["change"]) for r in read("separator_sensitivity.csv")])
```

## 适用范围

输入由短小的人造代码点字符串、注册的特意构造例和固定种子的两类面板组成。四个种子和面板规模在实现阶段选择，分隔符扫描为事后探索。一个查询下的候选比较共享距离，不提供独立频率估计。结论限于单位费用、实际相邻换位、指定候选集合及词表，无法给出真实转录纠错率。

