# 独立视觉与排练单评审

评审任务 `/root/review_visual`，负责人 `/root/p11`。评审者未参与实现。初评对象为 V1 提交 `6eedf79`。环境为 Linux、Python 3.12、Chromium 156.0.8078.79 与 PyMuPDF。以演员对词和场记发放排练单为验收场景。

## 先看画面

只看桌面、手机和印件时，能顺着 DISPATCHER 的 “Which clock are you using?” 读到 Lin 的括注和答句。虚线提示框、实线本人框、字号层级和明确的说话人让角色容易追踪。手机上一列纵排可以直接阅读。印件第二页并排的两句 “On three.” 能表达同时说，页脚的源行和版次在缩略图中需要放大。两页均为短场，无法凭这组图判断同一场次跨纸页的可识别性。[桌面](../evidence/desktop.png) · [手机](../evidence/phone.png) · [对开打印样](../evidence/printed.png)

## 导出和对稿

- 运行 `python3 -m unittest discover -s tests -v`，8 项通过。另运行 `inspect examples/last-ferry.fountain`，列出 12、12A、17 和三位角色。执行 `export examples/last-ferry.fountain --role Lin --scenes 12,12A --out OUT`，从 OUT 读取两场 JSON 和独立 HTML。
- 独立对照源文件 SHA-256 前八位 `613c3a99`。第一场导出提示 L11/L18、本人 L14/L15/L21；第二场本人 L29/L30/L37、提示 L34、同说对手 L40。逐行原文一致。Chromium 的 390 × 844 显示四个目标发言块、一组合说，横溢 0 像素；重新以 A4 导出 PDF，两页文字与随附 PDF 逐页相等。查阅了段落解析、备注剔除、前组提示、角色比较、双声部和导出的转义与覆盖保护。[原稿](../examples/last-ferry.fountain) · [示范排练单](../demo/sides.pdf)
- 实现声明的 Fountain 子集和多词全大写歧义均有文档。Final Draft 参照提到角色页首，独立压力校验发现长场次中这一差距会产生一张额外的空正文纸页。[参照](../research.md)

## 需要修正及复验

| 编号 | 情境、证据与影响 | 建议、负责人及状态 |
| --- | --- | --- |
| R1 | 生成单场 `INT. ROOM - MORNING #23A#`，之后放 40 组 RUTH 和 @Lin 发言，每人各一句，并以空行分段。两句分别为 `Wait for the chime, cue number NN.` 与 `My line in the scene, number NN.`，NN 从 01 到 40。导出 Lin，Chromium 设 `prefer_css_page_size=True` 打印。40 组齐全，输出却为 7 页：第 1 页有场号，第 2–6 页只有台词和源行号，均无场号、版次、纸页号。第 7 页仅有稿号和「Scene sheet 1 / 1」两行。排练时捡起一张续页无法识别所属场次或纸页次序。 | 让续页带角色、场号、稿号或可追溯标识和真实页序，避免仅页脚占一整页。由 P11 修正。独立复验应重印该 40 组场次并逐页抽取正文和页标，同时保留示例中两声部和源行的准确性。 |

V1 的短场资料准确且可读。长场打印直接关系到演员使用纸面资料；R1 待 P11 修正并重新打印后再验收。尚未对真实剧组工作量或纸质现场阅读速度作测量。
