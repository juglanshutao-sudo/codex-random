# 果园花边字典 · Orchard rules

书籍排版者可从一幅手绘 SVG 母题取得七种横向分隔线。选择群、指定节距与栏宽，就能将透明的矢量条带置入版面，或用裁好的单元铺满不同栏宽。样本以榅桲、天蛾和犬蔷薇为同一本自然随笔集设计；每种各印七条。乳白纸色只用于样张，分隔线单元保留透明底。

**[翻阅三页 A4 矢量印样](evidence/orchard/orchard.pdf)** · **[翻阅三页群对称校样](evidence/orchard/orchard-register.pdf)** · [榅桲的七个可拼单元](evidence/orchard/quince/units) · [135 mm 成品分隔线](evidence/orchard/quince/strips)

![榅桲的七种花边排列](evidence/orchard/quince/preview.png)

[天蛾样张](evidence/orchard/moth/preview.png) · [犬蔷薇样张](evidence/orchard/briar/preview.png)

## 生成与使用

核心只需 Python 3.10+。在项目目录运行以下命令，输出使用新目录。第一条示例为 118 mm 内文栏配 18 mm 完整节距，生成七个 18 × 12.24 mm 的单元及七个 118 × 12.24 mm 的分隔线。

```bash
python -B frieze.py motifs/quince.svg /tmp/quince-rules --pitch 18 --length 118
python -B -m unittest discover -s tests -v
```

在排版软件中导入 `/tmp/quince-rules/strips/p11g.svg`，保持原尺寸。要让这条滑移分隔线跨两栏，可改用 `units/p11g.svg`，沿水平方向以 18 mm 连续放置，最后裁到栏宽。也可直接重跑并改 `--length`。宽度范围 5–600 mm，节距 10–60 mm。高度随节距保持 0.68 倍，短栏允许只展示一个母题的局部。整页样张内的规则在节距超过 24.5 mm 时等比缩样，页尾印有比例。实际单元和成品条带总是原尺寸。

复印三页画册需要 Inkscape 及 Poppler 的 pdfunite。已在 Python 3.12.14、Inkscape 1.4 和 Linux 环境生成。成书 PDF 将文字转为曲线。打印选实际大小，右下角横尺应为 20 mm。

```bash
python -B print_edition.py /tmp/orchard-book motifs/quince.svg motifs/moth.svg motifs/briar.svg
pdfinfo /tmp/orchard-book/orchard.pdf
python -B tests/press_check.py
```

最后一项额外需要 NumPy 2.3.5 和 Pillow 13.0.0，用 Inkscape 逐个渲染仓库已交付的单元，独立检查墨迹。完整 3 页 PDF 的实测页面为 595.276 × 841.890 pt，pdfimages 未发现嵌入的位图。

## 读懂一节距

打开 [天蛾的结构校样](evidence/orchard/moth/register.png)。每行完整排出四个节距，浅绿栏是其中的第二个。黑色短线表示切口，可对照相邻单元两侧的残翼。蓝绿虚线标出镜轴，红箭头表示翻过水平中线后向右移动半节距，空心圆给出半转中心。比较最后两行：p2mg 的半转中心落在两条竖轴的中间，p2mm 的半转中心和轴线重合。

每次运行核心命令也会生成 `register.svg`。这张放大校样用于看切口和对称关系，实际分隔线的毫米尺寸以 units、strips 目录为准。用 `print_edition.py` 时另附合订的 `orchard-register.pdf`。

## 修改母题

从 [可编辑的榅桲原画](motifs/quince.svg) 复制一个文件。根 SVG 写固定的 `viewBox="0 0 100 80"`，直接子元素包含一个 title（1–20 字符）、一个 desc（1–36 字符）及至少一条 path。标题短名与学名进入样张。路径以 6 位十六进制填色、闭合轮廓、显式大写 M/L/Q/C/Z 命令绘制，所有锚点和控制点均在该坐标框内。软件导出的组、描边和相对命令需要先变为此子集。每条路径按源顺序叠印；空白处透出底纸。可编辑任一个填色或控制点并重印，以形成自己的版次。

## 七种条带

令 T 是横向一整个节距，H 是关于水平中线的反射，V 是关于竖直轴的反射，G 是水平翻面后横移半个节距，R 是绕一点转 180°。每条都具有 T。输出采用常见的 p1、p2 简写；符号在其他结晶学约定中不同，此处横向始终是无限延展的方向。

| 单元文件 | 在 T 以外使用的生成元 | 一节距内的母题数 |
|---|---|---:|
| p1 | 无 | 1 |
| p11g | G | 2 |
| p1m1 | V | 2 |
| p11m | H | 2 |
| p2 | R | 2 |
| p2mg | V、G | 4 |
| p2mm | V、H | 4 |

**生成。** 用横纵两个符号和一项横位移表示平面等距变换。横位移对整节距取模，在生成元下求闭包，每个元素产生一枚矢量印痕。确定所有与切口相交的整数平移副本后再按目标栏宽裁切，因此左缘可以保留从上一单元延伸过来的枝梢。变换整幅母题，所有笔画、墨色和线宽随之保持一致。

**两个难点。** 滑移平方回到一个完整平移，若把半节距当作版宽，会让镜像次序出错。另一个难点是母题跨裁线时只复制本单元会丢失一侧轮廓。为此样张刻意采用偏相切口，另用三单元直绘版比对拼合结果。使用天然高度对称的用户母题，成图可能获得超出指定生成元的对称性；附带三种非对称母题的实际墨迹另做了检测。

## 设计来源与使用情境

- 2020 年 5 月 5 日，Open Heart Designs 以实际书籍设计说明段间装饰用于停顿、场景切换和时间流逝。本项目据此将导出宽度设为真实栏宽并附可直接置入版面的分隔线。示范书稿和实际委托相独立。[Paragraph Separators in Book Page Design](https://openheartdesigns.com/2020/05/05/paragraph-separators-in-book-page-design/)
- 美国字体铸造公司 1900 年的印刷用品样本与 Henry T. Wyse 1911 年的排印示例，分别展示装饰销售目录和字与花边组合。查阅路易斯维尔大学馆藏展览说明，借鉴一种原画多行排印、同页对照的使用方式。所有动物、花果和原画曲线均为本项目绘制。[Printers’ Ornaments](https://library.louisville.edu/art/exhibits/printers-ornaments/introductions)
- David Eck 的 Planar Symmetry Groups 将无限平移方向与额外的镜像、旋转区分开，并以交互笔触呈现七种条带。这里借鉴同一母题变化群生成元的方法，延伸到透明 SVG 单元与实物尺寸。没有取用其程序。[Planar Symmetry Groups](https://math.hws.edu/eck/js/symmetry/symmetry-info.html)
- W3C SVG 1.1 第二版第 13 章的图例说明 pattern 的默认裁边会截断越界部分。采用用户坐标与明确的裁切范围，把相邻节距的越界印痕纳入后再裁切。在导入器兼容性上，当前只实测 Inkscape 和 PDF 回读。[SVG 1.1 · Gradients and Patterns](https://www.w3.org/TR/SVG11/pservers.html#Patterns)

原创程序、母题与样张归本项目作者。引用资料只用于研究，无第三方素材内嵌。Python 核心采用标准库；Inkscape（GPL）、Poppler（GPL）作为外部命令，NumPy（BSD）与 Pillow（HPND）仅用于离线复核。SVG 样张的字体随系统选择；PDF 保存本次字形轮廓。

## 验收与版本

| 阶段 | 目标、变化 | 实际测试与尚待检验之处 |
|---|---|---|
| V0 | 检查一次滑移和连续两次滑移 | 原点 (3,7) 经两次到 (27,7)，节距 24 mm。[可运行原型](spike.py) · [输出](evidence/v0.txt)。下一步加入完整闭包与裁边。 |
| V1 | 三幅原创母题、七群、21 个可拼单元、21 条实体栏宽规则、三页制版目录 | [六项功能测试](evidence/v1-tests.txt) 全过。400 × 272 px 单元的镜像、滑移、半转与误多出的半节距均按预期。三单元拼接与整体直绘的最大轮廓差异为墨迹面积的 0.0061%。[逐项原始数据](evidence/v1-press.txt)。已阅三张 PNG，未上实体印刷机，下一步由独立审查者检查边界及应用。 |
| V2 | 根据独立盲审修正输入承诺范围内的标题与学名越界，按宽字符预留并分行 | Inkscape 回读 20 个 W 的标题和 36 个 W 的学名。右侧最远分别为 405.59、409.58 CSS px，肖像始于 520.63；拉丁连字及全宽汉字也通过实测。[原始字框](evidence/v2-type.txt) · [独立报告](reviews/p10-visual-full.md) |
| V3 | 每个母题新增可打印的四节距结构校样，直接绘制半转中心、镜轴、滑移和裁口；成品目录保持清洁 | [八项测试](evidence/v3-tests.txt) 通过，覆盖七群轴线组合、p2mg 与 p2mm 的不同中心位置。重新跑完 [21 项轮廓和接缝检测](evidence/v3-press.txt)，最大差异同为 0.0061%。结构校样 PDF 为三页 A4，pdfimages 未发现位图。实体纸张/墨色打样仍待印厂完成。 |
