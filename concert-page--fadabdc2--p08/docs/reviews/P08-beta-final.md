# P08 Concert Page 独立终审

**结论：通过。** 复用上轮的两种等价分声部写法，现已输出完全一致的拍点、主音和变调来源。新增八度加倍在多声部、跨小节、压缩乐谱和公开样谱的检查中表现符合约定。

独立评审 /root/audit_beta，2026-12-02。以 git archive 从 4c5efed31dced02e540a60cd8cd7a33e10b7e043 提取 concert-page--fadabdc2--p08，在 Linux x86_64、Python 3.12.14 复验。没有参与实现。下列命令在项目根目录运行，REVIEW 为本报告同名目录。

```sh
python3 -B verify.py
python3 -B docs/reviews/P08-beta/p08-probe.py . ../p8-final /tmp/p08-concert
python3 -B evidence/check_published.py /tmp/p08-concert
python3 -B "$REVIEW/score-check.py" .
```

**旧反例。** 在第二小节把 divisions=2 放在第一声部之前，或在回退至小节起点后、第二声部之前，两种布局均把 D4 放在第 1 个四分音符位置并输出 D4，F4 同样在 3/2 位置输出 Eb4。以前第二种布局误写为拍点 2、实音 C4。真正的小节内分辨率变化、欠缺 chromatic、回退越界及缺文件均返回状态 2 和空 stdout，随后有效输入正常读取。

**加倍和来源。** W3C 的 double 元素默认为低八度，above=yes 表示高八度，其合用大提琴和低音提琴的官方示例在 written G2 声部中写入 chromatic=0、double。该例在项目的导出行上得到 G2/G1（43/31）。我另把延续的低八度、3/2 拍才生效的移调和高八度叠加到两种旧测试布局，分别从普通 XML 和 MXL 公开入口生成并重新打开两个 CSV，逐音符连接变调声明来源。四种组合中，拍点 1 的 D4 均为 D4/D3，3/2 的 F4 均为 Eb4/Eb5，另一声部起始 E4 均为 E4/E3。主/副音的数值差逐行等于来源所指定的 ±12。项目测试还验证原七个加倍例音、跨小节继承、微分音、全谱取消、part 过滤、无加倍的旧 CSV 架构和异常 double 声明。[W3C double](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/double/) · [W3C 乐例](https://www.w3.org/2021/06/musicxml40/musicxml-reference/examples/double-element/)

**真实输入。** 两个既有出版谱的 SHA-256 再次匹配。Lee Actor 导出 1,951 个音符、7 个声明，Mozart 导出 186 个音符、1 个声明；文件重开后所有已声明音符的 part/source/shift 均可关联，七个出版谱人工基准音通过。加倍的外部基准来自 W3C 乐例。这次审查未验证演奏音频。上述顶层命令均退出 0。octave-events.csv SHA-256 为 63945279c9ba3bd5207a6e169fc9bd764f4dc638a2d6aacf8afcbcdef265d29f，octave-changes.csv 为 95c94243d966f514dd2c24f862850040e563e23fde2afba55e8bfaff5f704904。
