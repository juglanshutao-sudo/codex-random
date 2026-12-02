# Blazon Block · 纹章印版工坊

在一份文本里排齐多枚原创纹章，点盾面上的任一笔找到对应的源行，改色或转向，然后印出一张仍能重新编辑的 SVG 图册。默认稿中，“The Alder House”的两枝叶片采用同一个印模，左右两个盾区独立上色，右枝水平反印。另两块分别示范整体覆盖和横向分区。

![三枚纹章的实际 SVG 渲染](evidence/atlas.png)

[打开工坊](index.html) · [矢量图册](examples/fieldbook.svg) · [原稿](examples/fieldbook.blz) · [桌面](evidence/desktop.png) · [窄屏](evidence/narrow.png)

## 工作流

项目目录中运行以下命令，浏览器打开终端给出的本机地址。页面只读取本地静态文件，编辑期间无需后端。Node 命令可单独排印同一份源稿。

```sh
python -m http.server 8000 --bind 127.0.0.1
# 另开终端
node print.js examples/fieldbook.blz /tmp/arms.svg
./verify.sh
```

1. 选择一枚盾，点击右枝或在 **Locate a layer** 选对应图层，编辑器会选中整条指令。把第一枚右枝的 argent 改为 or，或删除 reversed，对照同一块盾左右的效果。
2. 拼写错误会提示具体行列，**Go to error** 选中该词。修改后印样实时恢复。浏览器尝试将当前草稿保存在本机的 localStorage。
3. **Save source** 下载纯文本。**Export atlas** 下载含图版标题、图层行号、完整源文的独立 SVG。**Open roll** 可以重新打开前述两种文件；导出的 SVG 可用浏览器或 Inkscape 直接阅读。纯文本和 SVG 是可带走的保存副本。
4. CLI 检查语法后通过临时文件替换目的文件。语法出错会返回非零状态、打印文件与行列，已有输出不会被截断。

## 语言

每层缩进两个空格，整行注释以 # 开头。每枚 plate 或 part 从一个 field 或 divide 起步，再按书写顺序叠放普通纹与印模。一个 divide 恰好有两个具名 part，书写次序不限。分区可以继续分割；纵分的 dexter 为观者左侧，横分的 chief 为上部。内部矩形为局部定位基准，枝叶与动物按等比缩放，共同受所有祖先区块及外轮廓裁剪。

```text
plate "Evening Post"
  divide fess
    part chief
      field vert
      charge tern or at heart reversed
    part base
      field argent
      charge lozenge gules at heart
```

| 指令 | 可用词 |
| --- | --- |
| divide | pale（左右）或 fess（上下） |
| field | vert、sable、azure、gules、argent、or、purpure |
| ordinary 形 颜色 | chief、fess、pale、bend、chevron |
| charge 形 颜色 at 位置 [朝向] | sprig、tern、key、mullet、crescent、lozenge |
| 位置 | heart、chief、base、dexter、sinister |
| 反色印模 | ordinary、charge 的颜色还可写 counterchanged。按当前 plate 或 part 的底色互换，要求底层叶区恰有两种墨。普通纹和已叠印的图案不计入这两种底色。|
| 朝向 | upright、reversed（左右反射）、inverted（旋转 180°） |

每份图册最多 24 枚、100,000 个 UTF-16 代码单元。标题最多 42 个 Unicode 码点，层级最多 16 级。诊断从第 1 行、第 1 列计数，列与浏览器编辑选择同为 UTF-16 单元。此语言面向虚构创作和教学，使用一款盾型和上述有限词汇。历史纹章的自然语言、注册审核、CMYK 分色均超出此次范围。

## 同一印模穿过四个色区

[两版反色对照](examples/counterproof.svg) 与[对应源稿](examples/counterproof.blz)把同一飞鸟叠在蓝白相间的四分盾上。第一版始终印蓝，半只鸟隐入同色背景。第二版使蓝底上的鸟印白、白底上的鸟印蓝；两种墨仍然指回同一条 charge 指令。每个拥有反色图层的作用域只建立两张可复用的裁剪图，全张普通纹也可使用同样的反色。

复核脚本另印纯色飞鸟和无图案底版，取两图均完全着墨的内部像素作对照。在排除抗锯齿边缘的 3,698 个采样点中，固定蓝墨改变了 1,723 个，反色印模改变了全部 3,698 个，分区逐点符合对应的另一种底色。这项结果描述随附样张。[原始计数](evidence/counterproof.txt) · [复算脚本](raster_test.py)

## 为什么做这道工序

目标读者是要修订和交换一小套设计的纹章爱好者。DrawShield 的公开绘制页展示“输入描述、绘盾、保存文件和打印”的实际流程，其中的 Common Problems 明确提到缺少字段、墨色或拼错词。由此作出的设计判断是：具体的源位置和错误选中能帮助修改，特别是在一稿中编排多盾时。没有进行访谈或声称节省了已量化的工时。[DrawShield 创作界面与错误说明](https://www.drawshield.net/create/index.html)

2026-12-02 阅读以下参照的页面、源码说明或文档，未运行外部在线服务生成示例。

- DrawShield 的 Quarterings 文档展示嵌套和上层叠印。本作的具名作用域可组合纵、横分区，裁剪边界与所属源行可查；DrawShield 支持的分区、历史词汇和图案库显著更广。[DrawShield Quarterings](https://drawshield.net/docs/blazon-reference/quarterings.html)
- Heraldicon 的公开代码说明将徽章描述与实际布局分开，编辑页还提供 SVG 导出。本作共享同一编译器生成交互预览与独立图册，可以离线从图册内嵌源文恢复。此版未提供社区图形库、绶带或完整成就纹章。[Heraldicon 项目说明](https://github.com/heraldry/heraldicon/blob/main/README.org) · [编辑界面](https://heraldicon.org/arms/new)
- MDN 的 clipPath 示例与 userSpaceOnUse 说明给出绘制与裁剪的几何语义。实际用 Inkscape 渲染独立 V0 样片验证嵌套裁剪、镜像、透明外部，再在浏览器验证点击可见印墨定位源码。[MDN clipPath](https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Element/clipPath)

## 复核与来源

桌面与窄屏都实际操作过选版、点击印墨、输入错误与恢复、刷新重开、保存源文、导出后重新载入 SVG。verify.sh 还核查嵌套坐标与朝向、诊断行列、非法输入保留旧成品、图册重建逐字节一致。完整复核需要 Node 18+、Python 3.10+、Pillow、Playwright、Inkscape 与位于 /usr/bin/chromium 的 Chromium，可以绑定本地环回端口。实测 Node 24.22.3、Python 3.12.14、Pillow 13、Inkscape 1.4、Chromium 156；运行应用本身只需现代浏览器，CLI 只需 Node。

图案轮廓、示例作品、源码、版式均为本项目原创，采用 MIT 许可。界面由本机系统字体渲染，无随包外部素材。制作使用 Codex Designer 自主创作版的四方向比较与真机截图流程，脚本使用原生 JS、Python 和 Playwright。负责人 /root/p16；目录 blazon-block--8e47ad13--p16。[阶段记录](STAGES.md) · [独立评审](reviews/p14.md)
