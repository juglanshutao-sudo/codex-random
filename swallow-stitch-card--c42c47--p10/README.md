# 一线两面 · 燕归

一根线穿过同一张纸。正面的燕翼和背面的巢枝共用孔位；玩家在每一针之后翻卡，决定下一孔。三道原创题从七针的落羽逐步展开到二十七条必走线的归燕。

**屏上玩**　打开 [index.html](index.html)。浏览器限制本地文件时，在本目录运行 `python tools/open.py`，打开终端输出的本机地址。全程离线。要跨次启动保留进度，用相同端口，例如 `python tools/open.py --port 8451`。浏览器在当前地址自动保存三题各自的针序。

**纸上玩**　取 [A4 双面题卡](demo/cards-a4.pdf)，按原大 100% 双面长边翻转打印，每两页成一张。用 50 mm 标尺和四角十字透光对准，在圆心预打孔。线头在背面留尾，自 1 孔穿出到正面。每一步沿本面的实线或虚线穿入下一孔，绕长边左右翻纸。每条线在所属面至多走一次，所有实线均走过即收针。两种线型可黑白打印，底纹羽丝、叶脉和蛋形装饰没有针孔。

**在岔口**　主动翻看另一面能检查下一孔出去以后还有哪条线；“翻看”不会穿针。点孔或按“穿至”按钮会自动穿针并翻面。窄屏从放大孔图开始，拖动平移，点“看全图”看完整轮廓。走入死路后点“回看最近岔口”，在选中的针位点“从这针另试”；原路线存在分支记录中，点一下即可换回。展开“试望下一面”可检查候选孔下一面的直接出口。“针序与回看”也可导出 JSON。[独立编号答案册](answers/answer-key.pdf) 与题卡分开，红字为第几针，孔边数字为孔号。另见[解题笔记](answers/notes.md)。

| 题卡 | 物理孔 | 正 / 背必线 | 可选线 | 完整解数 | 走成死路的针序数 |
|---|---:|---:|---:|---:|---:|
| 落羽 · 入门 | 6 | 4 / 3 | 0 | 2 | 0 |
| 过檐 · 双岔 | 8 | 7 / 6 | 2 | 31 | 106 |
| 燕归 · 终局 | 14 | 14 / 13 | 2 | 5,668 | 40,184 |

解按固定正面起孔的逐孔顺序区分；走完两面最后一条必走线，立即终止。可选线各走零次或一次。同一段在两个面都有线时，两条线各自计数。完整解数含不同的可选用线；死路数计算用尽本面合法出边、仍漏必走线的完整前缀。

## 用纸码续玩

题卡正面留有 30 个格，起孔 1 已印好，之后每针追加一个孔号。三题的前缀分别是 Y1/、Y2/、Y3/。例如在“过檐”先从 1 穿至 2、再到 7，抄为 `Y2/1-2-7`。打开“纸码接续”输入后，会停在正面 7 孔；可以继续穿，也可以查看剩余实线。若这张卡已有另一条路线，会将其收入分支记录。每张卡背面可记录岔口、试穿孔和候选出口。页底的实体对位、纸码格与岔路草记见[正面](evidence/v3/final/paper-card-0.png)和[背面](evidence/v3/final/paper-card-1.png)。

要试分支复盘，可输入 `Y2/1-2-7-8-1-8-2-3-5-4-6-7-4`。点“回看最近岔口”，在第 11 针展开“试望下一面”，比较两种落孔，再决定从哪一孔另试。分支记录可在刷新之后换回。

## 如何验证

运行环境为 Python 3.12、Chromium、Python Playwright、PyMuPDF、Pillow 和系统 Noto CJK。浏览器玩法用原生 HTML / SVG / JavaScript，运行游戏无需安装这些 Python 图形依赖。以下命令在项目根目录执行，输出工具会拒绝覆盖现有结果。

```sh
python tools/ledger.py
python tools/ledger.py --v0
python tools/ledger.py --card feather --path 1,2,4,3,6,5,3,2
python tools/print.py /tmp/swallow-new-pdfs
python tools/check.py /tmp/swallow-new-evidence
python tools/revisions.py /tmp/swallow-new-revisions
python tools/lookahead.py
```

[枚举原始结果](evidence/v0-enumeration.txt) 、[V1 冻结证据](evidence/v1/check.json)、[V3 浏览器与印样回归](evidence/v3/regression/check.json) 及 [V3 岔路、触屏与纸码回放](evidence/v3/final/revisions.json) 保留完整针序、反例和访问状态数。物理孔在背面使用 `600 − x`；两册分别提取每页实际 PDF 圆心，按孔号与前页沿长边翻转后的坐标比较，全部 56 对圆心最大差 0.2153 mm。这个检查覆盖导出的纸样；真实打印机的套印误差取决于设备。[十二页印样总览](evidence/v3/regression/print-proof.png)

## 设计与先例

2026-12-02 查阅下列资料。图卡坐标、逐孔题目和插图均自行绘制；资料用于理解实物媒介与规则。

| 参照与查看方式 | 观察到的能力 | 本题采用与可核验的差异 |
|---|---|---|
| [多伦多公共图书馆 Froebel Collection，Box 9，第 5 页](https://tpl.ca/wp-content/uploads/sites/164/2025/09/frobel-collection-updated-may-2014.pdf#page=5)，馆方 PDF 与正文索引 | 按复杂度收集预打孔、以彩丝缝制的方卡 | 采用预孔和渐进题组。每卡另有两套必走边，穷举可检验死路。 |
| [Royal School of Needlework，Running stitch](https://rsnstitchbank.org/stitch/running-stitch)，针法步骤 1–3 | 表面针脚和下方针脚都形成可辨别的间隔 | 采用起落交替；本项目把间隔也编成可分岔的背面题目。 |
| [Euler Archive，Solutio problematis ad geometriam situs pertinentis](https://scholarlycommons.pacific.edu/euler-works/53/)，馆藏条目与论文摘要 | 以过桥路线讨论每条边恰好一次 | 使用边占用；额外保存面别。入门前缀 1、2、3 两次都想走正面，普通连笔可连，交替规则拒绝。 |

登记近邻中，Threadletter（20261201-2cf221aeab/P10）与针路编译器（20261202-3eeb2655/P12）求单面连笔或低跳针次序；Knot Reliquary（20261201-003cd6c1/P10）在交点分配上下；Pillow Pricking（20261202-7cefd08fc5/P11）通过四梭交叉与扭转形成花边。本题的下一步取决于针尖所在面；实际试玩可在“过檐”的合法岔口走入死路。

版式比较过四种方案：双图并置便于全局推理，会提前摊开背面；转盘式绣架保留手作感，会旋转孔号；档案翻页式在切换题卡时易误认换面；最终采用单张纵向翻看的纸样，孔号始终正立，针尖由边圈与文字同时标记。桌面并列操作区，小屏将操作区置于纸样下。阶段证据见 [迭代记录](evidence/stages.md)。

原创图、数据、程序与文档版本 V3，按 [MIT 许可](LICENSE) 开放。所引馆藏和教学页归各自权利人所有；项目无嵌入转载素材。中文字体由系统提供，PDF 含浏览器生成的字体子集。

[V3 独立复验 · 初审与终验](reviews/acceptance.md) · [本批作品目录](../_lab/batches/20261202-c42c47b00d5e/report.md)
