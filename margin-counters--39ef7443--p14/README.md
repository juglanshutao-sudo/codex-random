# 棋盘上的乘法
     
在纳皮尔的位置算术盘上，一枚棋值多少，取决于它放在哪一格。把 19 和 13 铺到两条边上，会得到九枚原棋。其中两枚 8 合成一枚 16，棋盘上便有三枚 16。你挑哪两枚进位，决定了终局那枚 32 的来历。

**开始上课**　打印[七乘七接局课卡（两页 A4）](examples/seven/print/packet.pdf)。第一页是当前棋盘，第二页是可剪筹码与记谱栏。学生拿到的是第八手的局面，尚未做任何进位。[配套接局文件](examples/seven/exchange.json)能带回另一台电脑继续走。正文底部有教师用解答。

![课卡印样：棋盘与可剪筹码](examples/seven/print/proof.png)

## 两分钟重演原典

在本目录运行，Python 3.10+，核心和 SVG 导出仅用标准库。

```bash
python counters.py show examples/19x13-start.json
python counters.py show examples/19x13-first.json --at 5
python counters.py compare examples/19x13-first.json examples/19x13-last.json
python counters.py tree examples/19x13-first.json m2
python counters.py tree examples/19x13-last.json m2
python counters.py verify examples/1206x604.json --complete
```

两谱的规范边码都是 1 + 2 + 4 + 16 + 32 + 64 + 128 = **247**。第一谱的 32 来自 (1×8) + (2×4) + (2×8)，第二谱的 32 来自 (2×8) + (16×1)。[逐手读数](examples/19x13-ledger.tsv)和[两谱比较](examples/19x13-comparison.txt)可直接检查。原书的第二例 **1206 × 604 = 728424** 有 121 手，留下 10 枚终棋。

## 亲手开局、改谱、接算

```bash
python counters.py start 7 7 --side 4 -o start.json
python counters.py moves start.json --limit 8
python counters.py slide start.json o0.1 1 0 -o next.json
python counters.py carry next.json o0.1 o1.0 2 0 -o pair.json
python counters.py tree pair.json m1
python counters.py finish pair.json --seed 22 -o done.json
python counters.py verify done.json --complete
python counters.py ledger done.json
python counters.py fork done.json --at 1 -o handoff.json
python counters.py finish handoff.json --order last -o alternate.json
python counters.py compare done.json alternate.json
```

每条写谱命令用 `-o` 保存，不加则把 JSON 写至标准输出。写盘前完成校验，失败的着法保留输入文件；同一路径可用于接着走。要改历史，从目标手数 `fork` 出新谱，再录入替代动作。`show` 会列出每个有棋格的位置和活棋编号。`tree` 也能回查已被消耗的父筹。`verify` 接受合法的中盘和溢出盘，`--complete` 要求规范收盘。

### 坐标与守恒

|动作|实体操作|棋谱约束|
|---|---|---|
|布阵|底边标 A 的置位，右边标 B 的置位，于交叉格放棋|右下角为 (0,0)，i 向左、j 向上。原棋 o2.1 代表 4 × 2。|
|斜移|沿等值线挪一格|改变量是 (+1,−1) 或 (−1,+1)，保留编号。|
|进位|同格两枚换一枚，移向左邻或上邻|两个活编号须不同；新筹 m1、m2……按实际进位次序编号。|
|收盘|把每条斜线上的孤棋收至底边，较高位则收至左边|从右下向左，再沿左边向上连续读最高 2n−1 个位置。每位至多一枚。|

设每格值为 2^(i+j)，布阵之和由分配律等于 A×B。一格斜移不变指数，同格二并一使指数加一。自动接算先归边，再逐级进位，权 2^k 只流向 2^(k+1)，所以可终止。手动走法也允许反向斜移。左折的连续读数边、相邻步长、原棋身份树均为本作的教学约定。

盘边长支持 1–25，因子为小于 2²⁴ 的非负整数，且每个因子必须放得进指定边。省略边长时自动配足结果位数。最高角仍有多枚时保留全部棋，原始读数仍然正确。例见[两格方盘中 3 × 3](examples/3x3-overflow.json)，最高格留有两枚 4，另有一枚 1。棋谱最多 20,000 手，读取上限 4 MB。报错中的手数从 1 起算；棋谱证明局面的合法性，不提供身份签名。

## 七乘七接局 · 给教师的解答

发下两页课卡。先让搭档各自指认来自 1×4、2×2 与 4×1 的三枚筹。甲先合并前两枚，乙在自己的副本上先合并后两枚。把每一枚新筹的两个父编号写下来。两人最后都读出 **32 + 16 + 1 = 49**，再比较各自的 16 或 32 是否包有 o0.2。分歧依后续选择而定。可用以下两条固定分支保证得到不同来源。

```bash
python counters.py carry examples/seven/exchange.json o0.2 o1.1 3 0 -o team-a.json
python counters.py carry examples/seven/exchange.json o1.1 o2.0 3 0 -o team-b.json
python counters.py finish team-a.json --order first -o team-a.json
python counters.py finish team-b.json --order last -o team-b.json
python counters.py compare team-a.json team-b.json
```

要发自己的题，执行 `python counters.py card handoff.json class-pack` 生成棋盘与剪筹两页独立 SVG；已有归并筹时，另附按活筹编号查阅的原棋来源页。加 `--pdf` 用本机 Inkscape 和 Poppler 的 pdfunite 合为 PDF，中文字体推荐 Noto CJK。预制 PDF 已转曲，可直接打印；SVG 仍保留可选文字。A4 可剪筹版支持边长 1–8，更大棋盘用 CLI 重演。

## 历史线索与实现证据

- 纳皮尔《Rabdologiae》(1617)，位置算术乘法章，扫描册第 84–85 页，原书印页 138–141。19 的边码 a,b,e 与 13 的 a,c,d 相交，注释详列两枚 8 如何合进 16，还给出第二个大数例。这里把奇点方向译为坐标：原书由 ♈ 向 ♉ 记第一因子，对应本作 i；由 ♈ 向 ♋ 记第二因子，对应 j。原书图像与文字未收入课卡。[扫描与馆藏注释](https://sliderulemuseum.com/Papers/Napier_John.Rabdologiae.1617.Edinburgh.pdf#page=84)
- Sidney J. Kolpas 与 Erwin Tomash 在 MAA *Convergence* 的简化图把 1 放在右下，底、右边均写二次幂，西南—东北线等值。本作采用这种读图方向，并为有界纸盘另定连续读数边。文中还涉及倍增、减半等操作，本课集中于乘法和归并。[原图与简化图，图 11–12](https://old.maa.org/press/periodicals/convergence/john-napiers-binary-chessboard-calculator-simplified)
- W. Kusner 的 Plate III 单列了可摆放与拖动的二进制筹盘，可在示例中按步或一次算完。借鉴“先摆后读”的活动节奏，我们增加可分享的分支棋谱、双路径原棋见证和可剪课卡。[Napier’s Bones · Plate III](https://wkusner.github.io/napier/)

这些是对原典与现有教具的观察。两人交换半成品、争论同值筹的来历有助于理解进位，这是本项目的教学假设，尚未做课堂试教。

|阶段|可复查材料|
|---|---|
|V0|[预设、通过条件](studies/V0.md)、[独立指数桶探针](studies/bucket_probe.py)、[原始输出](studies/v0-output.txt)。证明守恒及叶子分区，暴露同值跳格无法被单纯数值检查识别。|
|V1|[物理棋盘和证谱](board.py)、[命令入口](counters.py)、[印样生成](paper.py)。把桶模型换成逐格动作，加入从中盘分支、逐枚来源、边界保留与两页课卡。|
|验算|[与主逻辑分开的重读器](tests/oracle.py)按物理边次序重读每一位，逐手核算棋值及原棋分区。[3,072 次输出](studies/sweep.csv)覆盖 0–31 的全部有序因子组合，各用种子 17、29、41。[实测记录](studies/v1-tests.txt)涵盖非法着法、反向斜移与任意混合开局、中断回放和最大输入。|

```bash
python studies/bucket_probe.py
python -m unittest discover -s tests -v
python studies/sweep.py > rerun.csv
cmp studies/sweep.csv rerun.csv
```

印样在 Inkscape 1.4、Poppler、Noto CJK 环境中生成，面向实体纸盘。已打开并检查两页 A4 栅格化成品，未做实体裁切。设计时比较过单页大棋盘、左右对照双谱、逐手翻页与双页剪筹四种组织；选双页是为了让剪下筹码后棋盘仍完整，并给搭档留下手写栏。

## V2 · 纸上即可复核

独立评审从七乘七第八手分别用种子 1 和 3 接算，发现旧纸卡给两谱印了相同的筹码。另在三格盘中，旧读法漏掉最高格的重叠棋。[原始评审和复现命令](docs/reviews/arts-v1.md)

当前版的溢出卡按每枚计值，并在盘上列出完整算式。可比较[两枚 4 的封盘](examples/print-cases/overflow-2.pdf)与[三枚 16 的封盘](examples/print-cases/overflow-3.pdf)。每一枚活进位筹均在附页列出原棋，纸面就能读出种子 1 的 32 含 o0.1，种子 3 的 32 含三枚原棋，其中没有 o0.1。[种子 1 课卡](examples/print-cases/seed-1.pdf) · [种子 3 课卡](examples/print-cases/seed-3.pdf)

运行 `python studies/recheck_print.py print-check --pdf` 重建四项，实测列在[复验记录](studies/v2/paper-run.txt)。[实际 PDF 页面摘录](studies/v2/pdf-excerpts.png)取自 Poppler 栅格图。V0、V1 和 V2 可由各版清单和批次提交核对。
