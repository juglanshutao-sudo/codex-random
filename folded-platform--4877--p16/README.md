# 折起站台

岸西站的两名乘客隔窗相望，递出一张车票，赶上一场雨。三张画都可以读两次。展开时，一列车、一段路、两把伞把人隔开；用手把中段压到纸背，两个人就读进同一句话里。

**从[三页实尺印本](art/platform-a4.pdf)开始。** 每页单独打印，选 A4 横向、单面、实际大小（100%）。页脚标尺应量得 50 mm。在项目目录可用以下命令打开：

```sh
xdg-open art/platform-a4.pdf
```

第一次做内折，可先单面打印[实尺试折单](art/practice-a4.pdf)。上下两对半环合成圆，中央两片钟面对出 17:42，就能换正篇；只对齐一头时，摊开检查折线两端。中栏的三幅表盘显示中折线向左或向右移 1 mm 会怎样。[展开试折单](evidence/practice-open.png) · [理想折态](evidence/practice-folded.png)

先读展开的画和句子，再按上下同名标记预折。正面朝上，在 A 处把右边纸向背面折，展开；在 M 处向正面折，展开。左边按住，将中段往背后收，使 A 和 B 上下各一对三角完全重合，压平。B 是对位点，折痕只有 A 和 M 两道。如想先看效果，[六态并排图](evidence/sequence.jpg)左列为原页、右列为折后。[折态 PDF](art/folded-witness.pdf)可放大看缝。

![三幕站台图左侧展开、右侧合拢，两只钟、一只纸鸟和一把伞先后成为两个人之间的连接](evidence/sequence.jpg)

## 三幕

| 页 | 展开 | 折起 |
|---|---|---|
| 17:42 隔窗 | 我看见车窗里一排倒影，最后才认出你。两只时钟下，两人等在不同位置。 | 我看见你。两只表盘对合于同一时刻，两人站到同一只钟下。 |
| 17:49 递信 | 你递来一张旧车票。我把它叠成一只鸟。票孔与折角各在一端。 | 你递来一只鸟。折角连接成一只振翅的纸鸟，递和接的手分居两侧。 |
| 18:03 避雨 | 我们共用一个站名，却从没共用一把伞。展开时各有一把伞。 | 我们共用一把伞。两片伞顶相合，伞下留下两人和一根伞柄。 |

## 纸面、文件和复验

输入为本项目的[三组句段、场景矢量和毫米坐标](plates.py)。输出为 297 × 210 mm 的三页印本。折态 PDF 从该印本两侧裁取并重新并排，页面为 180 × 210 mm。按左边缘量 A = 90，M = 148.5，B = 207 mm。藏至背后的纸为 117 mm。模型假设纸厚为零、折线平行、全页等比例输出。折后 PDF 使用矢量裁切，读屏或全文抽取可能触及隐藏句段；两态的完整朗读文本见上表。

在本次制作环境，Inkscape 1.4、Python 3、PyMuPDF 1.26.6 和 Pillow 13.0.0 可从零生成并检查。渲染字体为 Noto Serif/Sans CJK SC 与 DejaVu Sans Mono。在使用已附印本时，仅需 PDF 阅读器。要重建到新目录并复检：

```sh
python -B build.py --out /tmp/folded-platform-proof && python -B verify.py --out /tmp/folded-platform-proof
```

修正第三幕后，打开时两只手到各自伞柄连通墨线的最近肤色像素中心距离分别为 0.354、0.250 mm，折起后在伞下 y=95 mm 处只有一根柄。试折单的上下靶心相距 127 mm，三幅实尺钟样展示 M 的 −1、0、+1 mm 偏移。数值属于 A 固定、折线平行的数字模型。

原始矩阵与校尺均经数字检查。四种非法几何输入会被拒绝。M 误置 1 mm 的对照会引入 2 mm 横向误差。打印机缩放、纸纹、克重、折叠手感和真实读者的视觉理解尚待实物检验。[实验协议](evidence/protocol.md) · [V0 截面数值](evidence/v0-section.json) · [V1 成品检验](evidence/v1-check.json) · [V1 独立评审](reviews/edition/V1.md) · [V2 握持复测](evidence/v2-grip.json) · [V3 试折及总检验](evidence/v3-check.json) · [设计及自查](evidence/design.md)

## 来源与差距

- Nick Robinson 在 British Origami Society 的折法说明中区分山折、谷折、预折，并说明相反方向的两道预折可组合成褶。本作给两个折点和落点分别命名，在上下边双点对齐；参照提供了空间过程图，正篇只放短句和标记，另做一页附侧视图的实尺试折单；低厚度截面图无法传递实际纸张的触感。[Valley & Mountain folds](https://www.britishorigami.org/cp-resource/valley-mountain-folds/)
- Smithsonian 对 Al Jaffee 的 MAD 背封 fold-in 的报道记录了折动纸页改变画意的创作实践。本作采用同一张纸容纳前后两读的叙事语法，各页用同一人物作连续故事。与藏在繁密大画里的讽刺谜面相比，本作的车票折角等轮廓在展开时更容易提前认出。[The Madcap History of Mad Magazine](https://www.smithsonianmag.com/arts-culture/madcap-history-mad-magazine-unleash-inner-class-clown-180985063/)
- Cleveland Museum of Art 的广重《大桥安宅骤雨》藏品页记录了相逆行人、远岸和斜向细雨形成的空间层次。第三幕将远城剪影、大块伞面和不同长度的斜线分开；规则的矢量边缘与木刻的印色变化仍有距离。[Sudden Shower over Shin-Ōhashi Bridge and Atake](https://www.clevelandart.org/art/1921.318)

句子、虚构站名、角色轮廓、景物、构图与程序均为本项目原创。外部参照只用于研究。原创建模代码按 MIT 授权；原创图文可按 CC BY 4.0 使用，署名“折起站台 / The Folded Platform”。字体的嵌入子集依原许可，详见 [Noto](licenses/Noto-CJK.txt) 和 [DejaVu](licenses/DejaVu.txt)。[代码许可](LICENSE) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

[独立初审、终审及受审提交](reviews/README.md)
