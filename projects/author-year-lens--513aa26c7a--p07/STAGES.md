# 阶段记录

## V0 · 最小碰撞实验

目标为验证同姓同首字母时的全给名展开与无关姓氏的隔离。冻结输入包含同年 Julia Cole、June Cole、Lia Reed 三项。`python -B evidence/v0/probe.py` 输出初始与最终标签。`pandoc --citeproc --csl evidence/v0/probe.csl --bibliography evidence/v0/input.json evidence/v0/cites.md -t plain --wrap=none` 对同一引用集合输出 Julia Cole 2020、June Cole 2020 和 Reed 2020。原始输入、原型、样式、命令结果及版本在 `evidence/v0/`，文件摘要在该目录 SHA256SUMS。此时尚无合作者、机构、修订比较及年份后缀。

## V1 · 完整可审版本

新增两个固定样式、每个冲突块的逐轮身份集合、书目后缀分配、缺字段提示，以及命令行导出、重开和修订比较。独立对照发现，同一原始冲突块内，两个完全同作者的未决作品可能随另一未决子组共同增加姓名显示深度；据实际 Pandoc 渲染修正该逻辑，并加入四个作品的回归用例。

运行 `python -B -m unittest discover -s tests -v`；9 个测试均运行成功，含 7 次独立处理器文档渲染。原书目及修订书目各 9 项，两种样式的 28 作都逐项比对。当前示例中的三个元数据编辑影响六条标签；原始输出、首次 28 作末端跨 z 的结果、测试运行都在 `evidence/v1/`。阶段清单包含源码、样式、测试和示例的 SHA-256。后续独立审查及其修复尚待实际发生。

## V2 · 独立反例修复

首轮独立审查发现严格前缀作者表与 J/J. 的输出不同于所附 CSL。修订前、后分别运行 `python -B reviews/probe-practical.py`，原始结果为 `evidence/v2/before.txt` 和 `after.txt`。修订前两处 editor 有差异，修订后同一探针六组样式对照全部一致。内部比较将真实可见作者与 et al. 标记分开，按实录给名决定是否初始化，输出时才统一单字母的点号。`J` 与 `J.` 的报告保留各自原形。三人/六人的新增回归只展开到第四位；统一姓名点号后的未编辑引文一并缩回。11 项测试全部运行成功，含对两版输入分别与 Pandoc citeproc 比对、CLI 导出、show 重开、轮次与受波及行断言。V2 文件摘要见 `evidence/v2/SHA256SUMS`。结构化姓氏粒子仍是该版本的已知限制。

## V3 · 结构化姓氏粒子

V2 对带 `non-dropping-particle` 或 `dropping-particle` 的 CSL 数据会中断，复现见 `evidence/v3/v2-particles.txt`。V3 将两类粒子纳入短名、长名和内部姓名比较，区分给名首字母是否相同与整段排印结果是否相同，在来源与操作轮次中列出实际使用的粒子。直撇号与弯撇号按 en-US 统一排印，来源保留原录入。测试还发现，机构名与个人姓氏字面相同不能独自触发个人给名展开；这一场景纳入类型分组及相应回归。

使用 `python -B lens.py analyze examples/particles.json examples/particles-cited.json` 检查七项记录。比较 `particles-revised.json` 时，仅修订一个粒子会改变同组两条标签。实测报告、JSON 导出及重开效果见 `evidence/v3/particle-*`。反例验证包括空给名、同形机构、已嵌入姓氏的同一粒子、原始撇号差异、非法粒子与 literal 混用。执行 `python -B tests/particle_matrix.py`，16 种表示组成 136 对，每对两项，每项分别用两种样式渲染，544 条与 Pandoc 3.1.11.1 均一致；逐项见 `pairwise.tsv`。执行 `python -B -m unittest discover -s tests -v`，16 项均运行成功。当前交付仍限两个实验样式、显式结构化粒子和声明的给名范围，代际后缀及语言相关姓名解析保留为边界。V3 清单为 `evidence/v3/SHA256SUMS`。
