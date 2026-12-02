# P13 Press Trace 独立终审

**结论：通过。** 原来在印刷件上无法区分的两种路点时间和两个整拍端点，现在均能从实际 PDF 中读出。演员卡完整保留最长示例的路点，分册和页序正确。

独立评审 /root/audit_beta，2026-12-02。以 git archive 从 4c5efed31dced02e540a60cd8cd7a33e10b7e043 提取 press-trace--fadabdc2--p13，Linux x86_64、Python 3.12.14。先打开两张提供的预览，写入 P13-beta-final/first-look.md，再检查更新说明、实现和打印流程。没有参与实现。下列命令均在项目根目录运行，REVIEW 为本报告同名目录。

```sh
python3 -B verify.py
python3 -B verify_print.py
python3 -B docs/reviews/P13-beta/p13-probe.py . ../p13-final-old
python3 -B press_trace.py compile examples/exchange-reblocked.json ../p13-final-ada --pdf
python3 -B press_trace.py compile examples/long-route.json ../p13-final-long --pdf
python3 -B "$REVIEW/pdf-check.py" ../ "$REVIEW"
```

**原路点与精度。** 以同一位置 (2,4) 作转折点，把抵达拍数从 2 改到 6，两张舞台图现在分别标记“1 @ 2”和“1 @ 6”。两张 SVG 散列分别为 6f7cb62a92de3bc4427689127ef415425cd3dc4ab376e17b1eb269dcea054b88 与 f816a12657c2f153673383e64e7819d3886c72851e7c9da0f35aba24afa6912f。实际 PDF 的演员卡也在对应行给出不同的拍点和同一坐标。100000 到 100001 的标题能清楚区分两个端点，100000.5 在演员卡上精确显示；在十亿分之一拍跨度内的非终止有理数见证读作 ≈100000.000000000333。几何重演仍给出原交换 3.5 拍相遇、改线路线的最近点 359/109 拍、距离平方 225/109。

**实际打开的手册。** 我从公共命令重新生成并用 PyMuPDF 打开改线版 6 页和长路线 8 页 PDF，逐页渲染并检查页码，尺寸均为 841.89×595.28 点的横向 A4。另打开 Ada 演员卡和 Lee 第 4 张演员卡的正常阅读尺寸渲染。Ada 的第 3.5 拍列出转折点 (3.5,3.5)、上后台/向右和速度 1.17；Lee 中间页的 36–47 拍连续，坐标与速度列无重叠。全书图像可见长路线一页舞台图、连续六页 Lee 演员卡、最后一页 Paz 停留卡。PDF 检查另按单元格重新读取 Lee 的 66 组拍点/x/y 以及 Paz 的零速停留，全部与输入一致。审查截图为本报告同名目录中的 reopened-packets.png、ada-card.png、lee-page-5.png，由本次新生成手册渲染所得。

全部命令退出 0。原几何测试的 80 组连续轨迹、严格阈值相等和无部分输出的失败路径继续通过。固定版本归档中 long-route.pdf SHA-256 为 068c764ae8ee9a6f9daf18690e1b1925abbd801d3f4147334cbd6fef1ba42062，reblocked.pdf 为 c919edb62c7d418af2707c961ef7dd7e3aab0df3facd4cdb72e37b58083de961。验收覆盖实际文件和版面，没有进行实体打印或演员排练。
