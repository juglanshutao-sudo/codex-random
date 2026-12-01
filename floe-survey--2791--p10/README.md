# 冰湖测线

从 E 营地出发，取至少两个样点并带回营地。每一段冰线只承受一次通行，过线后连返程方向也会断。远处的高分样点是否值得绕路，取决于你还能沿哪条路回家。

**[下载五页 A4 游戏册](fieldbook.pdf)**。第一张是带答案的训练环，之后是四张可单面打印的任务地图。每步划掉一条冰线，记下站号和余粮。带数值的圆站初访取样，无数值的空圆是普通路口，方站初访补两份粮。成功回到 E 后，以样值与余粮之和计分。没有取足两种样本、受困或在湖上耗尽口粮，本局得零分。

![白桦浅湾游戏纸](evidence/field-sheet.png)

## 在终端玩、续局或核对纸面路线

规则引擎只需 Python 3.10 或更高版本。种子与站号串一起标识一局，查询不需要联网。

```sh
python3 floe.py play 17
python3 floe.py play 17 EABC
python3 floe.py replay 17 EABCDHGFE
python3 floe.py solve 17
```

输 Q 暂停会给出续局命令。规则裁判按实际顺序结算补给、样本和终局。种子 17 的保障路线能以 20 分回营；穷举给出的最优路线经过 K、J，收齐五样，以 27 分回营。[已填写的任务单](evidence/returned.pdf)

## 自制游戏纸与验证

```sh
python3 -m pip install -r requirements-print.txt
python3 paper.py my-fieldbook.pdf 9 5 22 17 --guide
python3 paper.py my-route.pdf 17 --route EABCDHGKJFE
python3 -B -m unittest -v
```

种子从 0 到 4294967295。生成器先构造含补给和至少两个样点的返程环，再连通其他冰站；穷举裁判搜索合法行走序列，包括边已走过、剩余口粮与样点领取状态。V0 在 256 个种子上对照任意删边与保护返程环的生成器，得到 51 与 256 个可解地图。V1 增加完整计分、CLI 续局、可核验的 PDF 游戏册和种子回放。[立项、参照与设计](DESIGN.md) · [V0 原始结果](evidence/v0.txt) · [V1 核验](evidence/v1-all.txt)

纸册已经逐页渲染，验证限于数字 PDF，尚未实物打印。[教程样张](evidence/guide.png)

## 复盘岔路

`python3 floe.py debrief 9 EABC` 比较已经走到 C 时的两个选择。去 D 会取得补给，却无法再把样本带回营地。去 G 仍可拿 23 分，工具会给出可逐步重放的返营路线。复盘也接受已结束的路线。V2 的已填任务单按成功、受困和途中分别显示入库分数。V3 的岔路比较从当前状态穷举所有合法返程。参见[复盘实录](evidence/v3/fork.txt)和[测试结果](evidence/v3/tests.txt)。

## 纸册字体

游戏册和已填路线 PDF 将中文字体 Droid Sans Fallback 按用到的字形生成子集。原字体由 Android Open Source Project 以 Apache License 2.0 发布，随 PyMuPDF 1.26.6 所用的 MuPDF 1.26.11 提供。生成器取出的原字体与该版上游 Git blob `cc7d41d3483cafbbbda246ee4a2bb93f88a51835` 一致。再分发纸册 PDF 时请随附项目中的字体版权通知与许可文本。[随附原始通知及完整许可](third-party/DroidSansFallback-NOTICE.txt) · [上游字体](https://github.com/ArtifexSoftware/mupdf/blob/1.26.11/resources/fonts/droid/DroidSansFallback.ttf) · [上游通知](https://github.com/ArtifexSoftware/mupdf/blob/1.26.11/resources/fonts/droid/NOTICE)

[独立审查、冻结源码与最终复验](reviews/README.md)
