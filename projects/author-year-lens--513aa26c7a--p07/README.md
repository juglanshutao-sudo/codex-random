# 同引辨名室

一组书目有各自的 ID，排入正文却可能都显示成 `Cole 2020`。本工具从编辑指定的引用集合开始，记录每次显示首字母、展开给名、增加合作者或补年份后缀时，同一个标签下还剩哪些作品。比较两份书目可以看到修改一条记录后，哪些未动的引文也跟着变了。

## 快速运行

需要 Python 3.10+ 和带内置 citeproc 的 Pandoc（本次使用 3.1.11.1）。程序从 PATH 调用本地 pandoc，整个过程无需网络。在本目录运行以下核心演示。最后一行重新打开已保存的 JSON。

```sh
python -B lens.py analyze examples/library.json examples/cited.json
python -B lens.py compare examples/library.json examples/revised.json examples/cited.json
python -B lens.py compare examples/library.json examples/revised.json examples/cited.json --format json -o /tmp/lens-impact.json
python -B lens.py show /tmp/lens-impact.json
```

示例中，Cole 三篇文章先分成 J. 与 M. 两组，J. 组再展开为 Julia 和 June。编辑把第二篇的 June 改成 Julia，第一篇随之从 `Julia Cole 2020` 改排成 `J. Cole 2020b`。补进一位合作者后，Patel 组另两篇已经可以在显示第二位作者时区分。为机构作品补上 `Winter ledger` 后，两篇的 a、b 对调。完整修订见 `examples/revised.json`，逐条影响见 `examples/impact.json`。

```sh
python -B lens.py analyze examples/library.json examples/cited.json --style suffix
python -B lens.py analyze examples/series.json examples/series-cited.json
python -B lens.py show examples/report.json
```

`analyze LIBRARY SELECTION` 接收 CSL-JSON 数组和 JSON ID 数组，例如 `["cole-red","cole-ash"]`。`compare BEFORE AFTER SELECTION` 在同一集合、同一样式下比较。ID 必须在两版中存在，数字 ID 以十进制文本与字符串 ID 匹配。记录顺序只影响按引用顺序展示的行。重复 ID、未知 ID、格式错误和输入输出路径相同会产生诊断，退出码为 2。导出时按同目录临时文件替换目标，示例报告可在其他机器用 `show` 重开。

## 两个固定样式

| 设置 | editor | suffix |
| --- | --- | --- |
| 原始短名 | 一至二位作者全列姓氏，三位起显示首位 + et al. | 相同 |
| 补全给名 | 在发生碰撞的引文中，依作者位置尝试首字母及全名 | 关闭 |
| 增加姓名 | 仍有可区分的作者时逐位揭示 | 关闭 |
| 同标签同年 | 书目排序分配 a…z、aa、ab… | 相同 |

样式文件为 `styles/editor.csl` 和 `styles/suffix.csl`。两者都使用 en-US、逗号连接、每篇一条的独立引文、不加外括号。by-cite 依次考虑每位作者，可以在揭示第二位作者之前展开第一位的给名。只在仍冲突的块里继续。一个最初冲突块中的未决子组可能一起增加作者数；若完全写出所有作者也不能进一步拆开任何子组，就保留当前显示深度。机构 literal 作为完整名称，不参与个人给名展开。显示时英文直撇号统一排为右弯撇号。缺给名的个人保留姓氏并标记缺字段；同形标签没有提供作者身份判定依据。

书目排序先将标题按空白折叠、Unicode NFKC、casefold 后比较 Unicode 码点，空标题排最前，同键按原始字符串 ID 的码点排序。需要年份后缀的组单独从 a 起编号。运行端在引用集合的临时副本中将这一顺序写为 `call-number` 临时排名，让两个 CSL 文件在独立处理器上得到相同的排序条件。直接把原始书目交给其他处理器时，缺少该列会退回处理器自己的标题排序。

## 输入边界与报告

个人姓名支持 Unicode 姓氏，以及大写字母开头的拉丁给名、空格分词、连字符和单字母缩写。原始给名保留 J 与 J. 的区别。渲染长名时单字母统一加点。机构用 `{"literal":"Index Circle"}`。缺失作者列表时仅显示年，缺标题仍可用 ID 破同序。姓氏粒子可用 CSL 的两个独立字段录入。代际后缀、混合姓名表示或其他给名体系在选中时会报告不支持。年份采用单个 `issued.date-parts` 的四位公历年；月份、日期不参与排序或标签。输入为纯文本元数据。本实验限定这两个配置，不处理其他 CSL 样式、引文位置、前后缀、作者替代、语言转写或多引文折叠。

JSON 中 `rows` 保存每项的初始与最终标签、归一化来源字段和缺项；`collisions` 保存原始冲突组；`rounds` 给出可重放的动作、字段路径及动作前后的 ID 分组。字段重建模式下年份后缀另列组内书目顺序。`compare` 导出两份完整报告及 `changes`。其中 `edited` 记录涉及的原始 author、issued、title 字段，空数组表示同组其他记录变更。无关的未选记录不参加分组或分配后缀。

## 姓氏中的粒子

`non-dropping-particle` 会留在短标签中。例如 `{"family":"Meer","given":"Jan","non-dropping-particle":"van der"}` 初排为 `van der Meer 2022`。同年的 Julia van der Meer 进入选择后，两条标签都展开到全名。`dropping-particle` 在短名中省略，进入长名时显示。未拆分的姓氏字段也可包含空格，程序不会从给名末尾猜测粒子。粒子仅接受字母、空格、连字符、撇号，以连字符或撇号结尾时与下一个姓氏成分紧连。

```sh
python -B lens.py analyze examples/particles.json examples/particles-cited.json
python -B lens.py compare examples/particles.json examples/particles-revised.json examples/particles-cited.json
python -B lens.py show evidence/v3/particle-impact.json
```

例中两篇原本都显示为 `Boer 2022`。结构化粒子分别为 de 和 van，两人给名同为 Lena，editor 样式显示 `Lena de Boer 2022` 和 `Lena van Boer 2022`。把第二篇的 van 修订成 de 后，两项改排为 `Boer 2022a` 和 `Boer 2022b`。报告展示粒子字段路径，也保留 `d'` 等实际录入文本。机构名与个人姓氏同形时，两套表示各自决定是否展开姓名，处理器留下的同形标签列入报告的 remaining_collisions。

作者位置也会改变粒子能否消除冲突。两篇最初都排成 `Wu et al. 2020`，新增显示的第二位作者分别姓 Meer 和 van Meer。两者的 CSL 基本姓氏同为 Meer，给名 Jane 和 Jan 又同以 J 开头，所以最终会显示 `Wu, Jane Meer, et al. 2020` 与 `Wu, Jan van Meer, et al. 2020`。把同一对作者放到首位时，最初可见的姓氏已经不同。对嵌在 family 中的常见小写粒子（如 van der Meer、d’Arcy），新增作者比较采用去粒子后的基本姓氏。显式提供的 non-dropping-particle 字段优先，空字符串也保留其含义。

```sh
python -B lens.py analyze examples/coauthor-particles.json examples/coauthor-cited.json
python -B lens.py show evidence/v4/coauthor-report.json
```

## 多篇同时消歧

同一篇书目的最终标签取决于整份引用集合。示例中选 a、b、c 三篇时，a 为 `Lee, Jim Roy, Meer 2020`。仅选 a、c 时，同一篇变为 `Lee, Roy, Jan van Meer 2020`。第三作者是否需要给名，取决于第二作者在整组中承担的区分作用。

```sh
python -B lens.py analyze examples/group-library.json examples/group-cited.json
python -B lens.py analyze examples/group-library.json examples/group-pair.json
python -B lens.py show evidence/v5/group-report.json
```

默认 `--engine citeproc` 将整份选集作为一个文稿送给 Pandoc。它分别运行关闭消歧的样式与发布样式，直接读取每条引文的初始、最终标签。`processor` 提供 Pandoc 版本、样式文件 SHA-256 和解释方法。`remaining_collisions` 列出最终同形标签，包括资料显式提供空给名时处理器可能留下的歧义。姓名字段的缺失与显式空字符串会分别传入处理器。

- `field-projection` 从处理器输出中逐位匹配录入姓名，按作者位置重建揭示合作者、首字母、全名和年份后缀。报告检验每条轨迹能重现最终标签。中间轮次是对可见字段的解释，Pandoc 的内部执行顺序没有作为日志导出。
- `style-replay` 用于姓名在排印文本中无法唯一匹配的情况。程序实际切换 CSL 选项，依次渲染开启姓名数量消歧、再开启给名消歧、最后使用完整样式。每个有变化的步骤都记录处理器实际输出。如中文姓李配拉丁给名，citeproc 可以把姓和名紧排，报告会采用此方式。
- 缺少 Pandoc 时默认命令报错并保留已有导出。显式选择 `--engine local` 可用原有 Python 近似算法查看数据，文本和 JSON 都标记为未经 citeproc 核对，复杂引用组可能出现不同标签。`show` 重开已保存的两种引擎报告仅需 Python。

## 验证

```sh
python -B -m unittest discover -s tests -v
python -B tests/oracle.py examples/library.json examples/cited.json
python -B tests/oracle.py examples/series.json examples/series-cited.json
(cd evidence/v0 && sha256sum -c SHA256SUMS)
python -B tests/particle_matrix.py > /tmp/lens-pairs.tsv
python -B tests/position_matrix.py > /tmp/lens-positions.tsv
python -B tests/multi_matrix.py > /tmp/lens-groups.tsv
sha256sum -c evidence/v5/SHA256SUMS
```

单测覆盖分裂次序、缺给名、机构同形、相同作者、28 作、输入置换、未选书目、异常输入以及 CLI 导出重开。完整测试套件及默认渲染均需要带内置 citeproc 的 Pandoc。V1 实测使用 Pandoc 3.1.11.1，两种样式都在原书目、修订书目及 28 作序列逐项比对，另检验多位作者同首字母时的显示深度。原始结果见 `evidence/v1/`，阶段记录见 `STAGES.md`。V1 清单在冻结提交 `3f215186` 的项目树上复核，V2、V3 清单分别对应冻结提交 `c32ae6441`、`405b371c3` 的项目文件，V4 清单对应 `92043e2f0`。

V2 修正两种常见录入情形。相同作者前缀的长书目须显示首位真正多出的作者；`J` 和 `J.` 输出相同首字母，但原录入差异会触发展开。逐项修复前后与外部处理器的输出在 `evidence/v2/before.txt`、`after.txt`。

V3 含 16 项测试。组合对照将 16 种姓名表示两两配对（含自身），两种样式下共 544 条引文。逐条 Python 与 Pandoc 输出保存在 `evidence/v3/pairwise.tsv`，第二位合作者另有处理器检验。两种样式均按本项目声明的 en-US 条件运行。

V4 含 19 项测试，增加 18 种姓名组合在四种作者位置及两种样式上的 288 条逐项对照。原先的 544 条组合也随测试重新与 Pandoc 渲染核对。V3 终审反例修复前后两次原始 CLI 和 citeproc 输出、完整位置矩阵见 `evidence/v4/`。

V5 的多项对照用固定随机种子独立生成 48 组三篇及 48 组四篇引文。原始 CSL-JSON、原 ID 与原样式直接输入另一个 Pandoc 进程，结果与 CLI 的 672 条标签及重放轨迹逐条核对。外部进程检验文稿编排、选集、输入字段、标签和解释的一致性；两端使用同一 citeproc 实现。

## 参照、需求与许可

- [CSL 1.0.2 消歧规范](https://docs.citationstyles.org/en/stable/specification.html#disambiguation) 描述姓名、年份后缀、by-cite 和其他策略。本实验公开两个固定样式及其排序条件。
- [Zotero 姓名消歧说明](https://www.zotero.org/support/kb/given_name_disambiguation) 记录用户因引文突然出现名或首字母而查找姓名录入差异的需求。这里可查看具体碰撞 ID，并重算元数据修订前后受影响的引文。
- [CSL 处理器测试集](https://github.com/citation-style-language/test-suite) 采用独立输入、样式和期望渲染的对照方式。这里的合成测试书目及两份 CSL 均为本项目原创，对照端实际调用 Pandoc citeproc。
- 既有项目 citation-hop--c792--p06 关注引用闭包，bib-portage--993475da--p07 关注书目键的移植。本项目输入为已确定的键，交付正文可见标签的冲突来源和修订影响。

原创源码、样式和合成示例采用 MIT 许可，见 LICENSE。参照资料保留其各自许可；运行无需网络与第三方 Python 包。默认引擎使用另行安装的 Pandoc，其许可由 Pandoc 项目提供。未在编辑部生产稿或文献管理器插件中验证。
