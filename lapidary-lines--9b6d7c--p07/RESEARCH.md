# 参照与迭代记录

2026-12-02 阅读下列指南、参考样式结果与已出版实例。公开资料说明复原、缩写和数量约定，实用场景是编辑在校样出清前查回节点和责任属性。

| 已核对的参照 | 可直接核对的现象 | 本项目的对应操作与差异 |
| --- | --- | --- |
| [EpiDoc 9.9，Editorial restoration](https://epidoc.stoa.org/gl/latest/trans-restored.html) | 指南展示两个 supplied 跨 w/name，在伦敦式下合为 [diui Tra]iani。低确定度希腊文示例在方括号内带 (?)。 | 在测试中录入两处独立节点和词间空格，断言编辑列的合括号、刻面尾文以及两个来源地址；原例碑 α 行展示低确定性。 |
| [EpiDoc 9.9，缺字数量已知](https://epidoc.stoa.org/gl/latest/trans-lostcharknown.html) 与 [数量未知](https://epidoc.stoa.org/gl/latest/trans-lostcharunknown.html) | 同一已知缺三字在 Panciera 与 Duke 样式中符号不同。未知数量用 extent="unknown"，仍要指明 unit。 | 校样在两栏明示 ⟨lost 3 char⟩ 或 ⟨lost ? char⟩，清单保留原始属性。例碑 B 面另加入缺损以行计的反例，验证不会平白插入整行。 |
| [TEI P5，第 4.12 版，ex](https://tei-c.org/release/doc/tei-p5-doc/en/html/ref-ex.html) | 元素定义为编辑扩展缩写时加入的字母；Rd 与 R(oa)d 示例在同一 choice 内。 | 测试实际使用该节点次序，即使 expan 在前，刻面仍只取 Rd，编辑读作 R(oa)d。 |
| [IRT 27，Dedication to Commodus](https://inslib.kcl.ac.uk/irt2009/IRT027.html) | 真实出版页面同时给出 edition、diplomatic 与 XML。在第 4 行的短片段中，p 前的 im 由编者补足，co 与 s 之间插入 n。 | 将该短序列放入现代命名空间的最小封装，校对 [im]p(eratori) VI co(n)s(uli) IIII。刻面采用编码提供的字母大小写，以 ◇ 标出复原处；原出版页有自己的大小写和缺损符号。样例是明确标注的局部重新编码。 |

## V0 · 来源和尾文字

最小树用独立的 ElementTree 探针逐段记下来源与补字状态。直接拼接产出 diui Traiani!，剔除两处补字后的可见字母为 iani!。实际输出含五段记录，可从 [原始表](evidence/v0/result.tsv) 重算。V0 尚无命名空间约束、稳定 XML 地址或文件发布。

## V1 · 完整校样

事件解析时保留元素起始行号、有序混合内容和同名兄弟序号。行边界与补字来源分开保留，因此版面可合括号，证据仍指向独立节点。通过 CLI 生成原创双语例碑八行和 IRT 短摘录一行，再对未支持的选择与异常缺字数生成可回查的两处诊断。实际回读四类 UTF-8 文件，演示与测试随源码提交。

已知边界包括出版者专用约定及完整 TEI 语义，遇到未支持的元素会留下需要复核的占位。刻面投影描述的是 XML 已录入的物证判断。此次未独立判读石刻或测量真实编辑的用时。该版本适合交给未看过实现的评审员，用自拟 XML 核对两栏与来源清单。

## V2 · 修正评审复现的错行

输入放在 [review-crossing.xml](examples/review-crossing.xml)。独立评审给出的 hi 测例在原版本中把 V 放在第 3 行，lines.tsv 缺少第 4 行。我们另加有竞争读法的 app 和两个 choice 分支，三个回归测试在改动前均失败。

| 问题 | 改动 | 实际回读结果 |
| --- | --- | --- |
| 未支持的行内包裹吞掉行界 | 在保留待审记录的同时单独遍历无歧义的 lb，按其地址建立下一行。 | 行号从 3、5 恢复为 3、4、5。第 4 行为 ⟪review⟫V，hi 诊断仍在。 |
| 竞争读法有不同的行界 | 遇到 app/choice/subst 内的行界，插入待定位置，后续独立的 lb 重新确定行号。 | 对含第 7 和第 8 行两种候选读法的 app，Y 移到 ? 行，Z 留在第 9 行。 |
| choice 的清单拼成 PRPraeR | 分别记录 abbr、expan 的源元素；嵌套 ex 同时保留自己的地址。 | 第 2 行分别列出 PR、PraeR、rae；两栏仍读 APRB、AP(rae)RB。 |

```sh
python3 -B -m unittest discover -s tests -p test_review.py -v
python3 -B lapidary.py examples/review-crossing.xml --out crossing-proof
```

第二条命令返回 1，三个诊断随校样发布。V2 当时的完整测试为 16 项。含未识别包裹的片段中，仅保留可确定的行位和已知外部尾文。[修正前](evidence/v2/before/proof.txt) · [修正后](evidence/v2/after/proof.txt) · [分支证据](evidence/v2/after/marks.tsv) · [行界诊断](evidence/v2/after/diagnostics.tsv) · [V2 测试](evidence/v2/test-run.txt)

## V3 · 直接读取已出版的整份 XML

V1 的公开实例曾重新编码为局部摘录。此次选用 I.Sicily 的两份原始文件，固定同一仓库提交并核对 Git blob 字节。两份文件包含完整头部资料、展品描述、释文和书目。I.Sicily 建议引用具体版本，文件内列出的档案 DOI、编辑者及 CC BY 4.0 许可均已保留。[数据和归属](examples/isicily/SOURCES.md)

- **多版本选取。** ISic000010 的两个 edition 均无 xml:id。原 CLI 提示按 ID 选择，两者均无法进入。新增版本目录，列出序号、subtype、xml:id、语言、责任人与位置；按序号选到 primary 的 4 行，3 处原文间隔点均在证据表中。g 直接含有字形时保留其字符及属性，只有外部引用时仍需编辑判定。[原错误](evidence/v3/before-10.log) · [可选版本](evidence/v3/editions-10.tsv) · [间隔点清单](evidence/v3/after-10/marks.tsv) · [TEI 的 g 定义](https://tei-c.org/release/doc/tei-p5-doc/en/html/ref-g.html)
- **读出碑上的称谓。** ISic000612 的第 2 行内，roleName 标明刻出的 στρατευσάμενοι。原校样给出待审占位；现按顺序读取其中的词和组合音标，9 行全部可校对。[原校样](evidence/v3/before-612/proof.txt) · [现校样](evidence/v3/after-612/proof.txt)
- **区分缺损标注的可信度与数量精度。** 同一记录第 8 行有 quantity="1"、unit="character" 和 cert="low"。原先只在 TSV 属性中看得到 cert，校样只写一字。现在两栏都显式保留 cert，并继续用 ≈ 表达 precision="low"。这两种属性可同时存在。超出支持值的 cert 留待复核。[当前清单](evidence/v3/after-612/marks.tsv) · [TEI 确定度与责任说明](https://tei-c.org/release/doc/tei-p5-doc/en/html/ref-att.global.responsibility.html)

```sh
python3 -B -m unittest discover -s tests -p test_corpus.py -v
python3 -B -m unittest discover -s tests -v
```

四项语料测试包含字节校验、版次选择和空字形的失败边界；全套实跑 20 项。本轮覆盖两份真实 XML 的主释文。派生词元版的全部词法标注、字形表外部映射和不同馆藏库的全部 EpiDoc 变体仍需另行验证。[测试实录](evidence/v3/test-run.txt)
