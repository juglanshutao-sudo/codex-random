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
