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

## V4 · 揭示第二位作者时的粒子比较

V3 终审探针从相同的三人作者表短标签出发，揭示第二位作者后，Meer 与 van Meer 因可见姓氏不同而过早分开。复跑 `python -B reviews/probe-final-practical.py`，V3 在 retained/editor 一项与 Pandoc 不同，其余三项一致。修复前原始输出在 `evidence/v4/review-before.txt`。V4 对已碰撞引文中新揭示的作者比较其 CSL 基本姓氏，再决定是否显示首字母或给名；最初可见引文仍按其显示标签决定冲突范围。对隐含的小写粒子和显式空粒子分别处理，保留原文供显示及字段核对。

修复后同一原始探针的四个样式条件均与独立 Pandoc 渲染一致。原例从 Wu et al. 2020，经揭示作者、初始化、展开全名三轮，得到 Wu, Jane Meer, et al. 2020 与 Wu, Jan van Meer, et al. 2020。完整输出见 `evidence/v4/review-after.txt`，可重开的阶段报告为 `coauthor-report.json`。将第二条的基本姓氏改为 Mar 后，展开在姓氏级结束，两篇都缩回短名。

`python -B tests/position_matrix.py` 验证同/不同粒子、同/不同给名及首字母、异姓、机构、缺给名和隐含粒子等 18 种对照。每组分别放在第一位、已显示的第二位、新揭示的第二位和新揭示的第三位，逐条运行 editor、suffix，288 个标签均与 Pandoc 3.1.11.1 一致。另测一次四篇书目在同一冲突块内按不同深度结束。`python -B -m unittest discover -s tests -v` 实跑 19 项全部通过，包括 V3 的 544 个标签。见 `positions.tsv`、`tests.txt` 与本阶段 SHA256SUMS。范围仍为两种 en-US 实验样式，未对其他语言独立订制的粒子规则作验证。

## V5 · 整份文稿渲染与可重放的姓名解释

与独立审查者 practical 核对三篇 Lee/Roy 引文、移除中间作品、逆序引文和更新第三作者姓氏四种输入。V4 对三篇同引时错误展开了两项第三作者的给名，修订第三篇还会虚报第一篇受波及。修订前后分别执行 `python -B reviews/probe-v4-practical.py`，见 `evidence/v5/review-before.txt` 及 `review-after.txt`。V5 默认以所选文稿的真实 Pandoc citeproc 初末标签为依据，八个样式条件逐项一致，修订报告只列出第三篇。

新增字段解释算法从处理器渲染中匹配作者数量、不同位置的姓名显示形式和后缀，按位置重放并检查最终文本。若源字段无法唯一解释排印（例如中文姓与拉丁给名紧排），改用同一处理器重跑样式开关，输出可核对的真实中间渲染。报告标明引擎、版本、样式摘要和解释方式。源数据中给名字段的缺失和显式空值会分别传递；处理器留下的最终同形组明确列出。没有 Pandoc 时默认命令保留已有导出并报错；另有明确标注的标准库近似模式。已保存报告可离线重开。

独立生成器使用种子 513075，覆盖 48 组三项和 48 组四项，含共享第二作者、同首字母、长度变化、机构与粒子、重复作者表，书目顺序和引文顺序相反。 `python -B tests/multi_matrix.py` 在两种样式下把原始 CSL-JSON 和发布样式直接交另一个 Pandoc 进程，并重放正常 CLI 报告每一步，672 项均一致（见 `generated.tsv`）。 `python -B -m unittest discover -s tests -v` 运行 24 项全部通过，包括旧有 544 与 288 条对照、真实样式开关回放、缺处理器和离线重开测试。该验证独立于项目的输入编排和解释代码，采用同一 Pandoc CSL 处理器；其他 CSL 实现和生产稿使用条件仍待另测。归档还包括三篇/两篇实际报告及其重开输出、离线诊断和当前文件摘要。
