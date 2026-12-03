# 对折以后，夜蛾醒了
**折墨社 · 夜行图版集第一辑**。从十九点十二分的旧油灯走到拂晓的泊船，六只虚构夜蛾各留下一幅折墨像和一段见闻。先看成品，再翻回左页原墨，沿折线比较右翅的断纹与空孔。

![六幅母版合看](evidence/six-plates.jpg)

## 翻读、试印与装订
- 在项目目录运行 `python3 -m http.server 0 --bind 127.0.0.1`，浏览器打开终端显示的本机端口。全部素材随册提供。按图版缩略图或左右方向键翻页，用「查看左页原墨」「揭开看转印」比较印前与印后。
- 打开「试印第七张」，在折线左侧落三滴墨。也可用 Tab 移到纸面，用方向键移动十字、空格落墨。调整压力和折轴，依次按「合纸按压」「揭开纸面」。压力为零时右半页保留空白。
- 「保存见闻卡 PNG」输出 1200 × 990 图像，含落点、压力、折角与纸纹种子。「保存参数」输出 JSON，「读回参数」恢复同张纸。浏览器允许本地存储时，同一地址会自动恢复上次试样。可用 [已揭开的示例参数](evidence/v3/specimen.json) 试读，对照[导出的示例卡](evidence/v3/specimen.png)。
- 揭开后在「把这张印迹收入封底」填写名字与手记，直接下载个人 A5 阅读本或 A4 双面拼版本。两个 PDF 都附有原始参数文件，包括原始文字。封底图文以 1480 × 2100 像素嵌入，主册六幅沿用原有 PDF 图文。[《渡纹蛾》个人阅读本](evidence/v3/personal-a5.pdf) · [个人双面拼版本](evidence/v3/personal-a4.pdf)
- [单页阅读本](print/reader-a5.pdf) 共 8 页，148 × 210 mm。[A4 拼版印刷本](print/booklet-a4.pdf) 用两张 A4 纸，选横向、实际大小 100%、双面**短边翻转**，关闭打印机的再次小册子拼版。四个印面依次为 8｜1、2｜7、6｜3、4｜5。把载有 8｜1 的外页置于外侧，两张沿中央竖线对折、套叠。封底留白可抽印作实物试样卡。

## 图版构成
每只的上下翅各用独立样条起稿。主册保存左页原墨和揭纸后两份母版。初始墨量为 12 位整数，纸纹由多尺度噪声、局部毛边和人工留白组成，逐点从原墨中扣除受印的一份。触须、足和躯干在揭纸后落线。图像透明层依光密度合成，色深是非线性的。试样采用同一压力分配函数。三滴墨固定在展开的纸面；改变折角时，每个湿墨像元的受印位置随折线反射。接触范围以外的墨留在原处。

| 图版 | 原创取舍 | 手记所见 |
|---|---|---|
| 灯芯蛾 | 上翅高举，两点环形灯孔 | 灶台结灯花 |
| 剪潮蛾 | 下翅抽出细长剪尾 | 渡绳量潮 |
| 缺邮蛾 | 呈钝方形的翼缘打出疏齿 | 雨后的信箱 |
| 霜窗蛾 | 两扇长留白与两侧短圆下翅 | 阁楼北窗化霜 |
| 钟摆蛾 | 墨核置于下垂的摆锤内 | 门厅座钟 |
| 灰帆蛾 | 最宽、最窄的一对长帆，色墨渐淡 | 天亮前的泊船 |

## 三个参照
于 2026-12-02 核对作品条目和文字。未复制原作图片或文字。
- Kerner 描述在折痕一边滴墨、按纸成形，再以自己的诗句为印迹作注。按原德文索引查看，直访站点返回 403。借此把每页手记和具体墨孔对应；本作固定六次夜行见闻，并可逐张切回原墨验证。[《Klecksographien》数字文本](https://projekt-gutenberg.org/authors/justinus-kerner/books/justinus-kerner-klecksographien/)
- MoMA 收藏页直访 HTTP 200，馆方说明 Warhol 为《Rorschach》在画布单側着色后垂直对折。这里显露受印面的局部失墨，并让读者用零压与满压比较同一滴。[MoMA 馆藏页](https://www.moma.org/collection/works/79749)
- Fundación MAPFRE 馆刊第 27 页说明湿水粉压合后揭起，以及作品系列所用模板。馆藏英文条目直访受限，核对馆刊西语原文索引。这里用独立翼形限定总体轮廓，十二个原墨及印后文件可查看纸纹怎样打断其边缘。[基金会馆刊](https://www.fundacionmapfre.org/media/publicaciones/revista-la-fundacion/2011/revista-la-fundacion-es-15.pdf#page=27)

## 设计和实证
比较四种编排：① 灯桌的深色聚光区能营造夜景，却压暗浅色受印空隙；② 折叠连续长卷利于时间叙事，但卷动中较难保持原墨对位；③ 标本抽屉的六宫格可总览，单幅图偏小；④ 纸样跨页将墨图与文字并置，保留固定折线。采用第四种，底部只保留六个缩略图，窄屏先图后文。正文用宋体、操作用无衬线、朱褐标示页次与时间。

[V0 原始实验及失败标准](evidence/V0.md) · [逐点墨量与重放摘要](evidence/v0-pairs.json) · [六张母版实测](evidence/masters.json) · [V1 检查记录](evidence/V1.md)。重建图像需 NumPy、SciPy、Pillow；排版另需 PyMuPDF、fontTools 及系统 Noto CJK Regular 两款 TTC。已交付全部图像及 PDF，读者无需安装这些库。

在项目目录运行下列命令。输出使用新的临时目录，制作工具会拒绝覆写成品：
```bash
node src/probe.cjs
node src/paper_probe.cjs
python src/anchor_probe.py
python src/anchor_probe.py --native
out=$(mktemp -d)
OPENBLAS_NUM_THREADS=1 python src/make_plates.py "$out/plates"
python src/make_book.py "$out/book" --assets "$out/plates"
python src/check.py "$out/check"
```
最后一项需要 Python Playwright、本机 Chromium 及打开本机回环端口的权限。代码、图像、文字和试样的权利说明见 [LICENSE.md](LICENSE.md)。PDF 含 Noto CJK 字形子集，附字体许可。

V2 的[折角反例和实测修正](evidence/V2.md)、V3 的[个人版印样和验收](evidence/V3.md)与[初审原文](reviews/product-initial.md)均保留。

版本 V3 · 登记 bf19e9e7。数字样张已实测，实体纸张上的网点和墨色未打样。

[V3 独立复验 · 初审与终验](reviews/acceptance.md) · [本批作品目录](../_lab/batches/20261202-c42c47b00d5e/report.md)
