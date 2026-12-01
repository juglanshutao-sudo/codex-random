# Meniscus Alphabet · 弯月面字母表

门钥匙、面包罐和最后一级台阶，在一所进过水的房子里各留下两行诗。每根管从两行各取一个词。空气中的字用直体，液体中的字用反白斜体。翻到下一张，同一支管的液面会上升，一部分笔画消失，另一部分浮现。

[阅读三联版 · 3 页横向 A3](art/edition/reading-strips.pdf) · [九张单幅原版 · 纵向 A3](art/edition/plates.pdf) · [诗行纯文本](art/edition/reading.txt) · [63 条管高记录](art/edition/heights.csv)

![Spare key 三联阅读图。液池从负十六毫米上升到正十六毫米，第二管里的 fits 逐步让位于 takes。](evidence/reading-strip.png)

先读 *Spare key*。第二管收进的两个词是 *fits* 和 *takes*。横向对照三格，*fit·* 变成 *f···*，最后四个位置都沉下去。图下的点代表已被遮住的字位中心。放大原图，还能看到弯月面从字形中间经过时留下的半个字母。

## 阅读与印制

横向版把同一首的三个液位放在一页，适合第一次阅读。纵向版每页只有一次曝光，可按顺序翻阅或把同一物件的三页并排陈列。两个 PDF 都带章节书签。按实际大小、单面印在 A3 上可保留原版尺寸；A4 可选适合页面。字形和管面都是矢量。数值标尺是模型中的毫米，图上的管宽和曲线采用放大比例。已检查 PDF 导出和屏幕渲染，纸张吸墨与印机色差仍需用实际纸样判断。

## 制作一版

在本目录使用 Python 3.10+。发行验证环境为 Python 3.12.14 和 ReportLab 4.4.9。查看已附 PDF 可直接使用本机的 PDF 阅读器。

~~~bash
python -m pip install -r requirements.txt
python edition.py --out my-edition
python edition.py --movement 2 --levels=-8,0,12 --out bread-tin
~~~

输出目录须为新路径。每次制作均写出两份 PDF、线性阅读文本和逐管 CSV。单页版按作品次序、液池自低至高排序。横向版每页至多并列三次曝光，四个或更多液位会续页；同一次输出的所有图共用一把标尺。

将 [score.json](score.json) 复制成自己的文件，再执行下面的命令。

~~~bash
python edition.py --score my-score.json --out my-prints
~~~

| 乐谱字段 | 编辑方法 |
| --- | --- |
| `edition` / `movements[].title` | 总题名最长 48 个字符，分题最长 40 个字符。可写 1–8 首。 |
| `air` / `water` | 写两行等词数的诗，每行 3–10 个词、最多 84 个字符，每词最多 12 个字符，词间一个半角空格。两行第 n 个词共用第 n 管。当前输入字符集为可打印 ASCII，随附作品为原创英文。 |
| `radii_mm` / `angles_deg` | 各管逐词设置半径 0.05–2.5 mm、接触角 0–180°。小于 90° 上升，大于 90° 下凹。 |
| `reservoirs_mm` | 1–12 个严格递增的液池液位，取值 −100 至 +100 mm。`--levels` 可临时重设。 |
| `liquid` | 给出表面张力 N/m、密度 kg/m³、重力加速度 m/s²。默认值模拟近室温的水。 |
| `pigment` | `verdigris`、`madder`、`indigo` 三种版画用色。 |

选用这套静力机制，是因为半径或润湿性改变同一字形露出多少，可以直接用相邻印张核对。默认的管阵混合润湿与非润湿表面，各支管代表可独立选取接触角的理想化材料。数值适用于窄圆管静力近似，未模拟进水时的瞬态过程。完整公式、视觉参考与许可证见创作说明。[创作说明](notes/method.md)

## 复验

~~~bash
python -B -m evidence.v0_probe
python -B verify.py
~~~

第二条命令需要 Poppler 的 `pdfinfo`、`pdftoppm` 和 `pdftotext`。它在临时目录重建两种开本、渲染所有发行页、核对变更像素和 63 条高度，测试极端液位与多页输入，并与打包文件逐字节比对。[独立评审与版本记录](notes/review.md) · [最终验证输出](evidence/verification.txt) · [文件摘要](evidence/final.sha256)
