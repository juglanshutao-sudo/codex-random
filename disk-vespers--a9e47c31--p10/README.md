# 晚祷窗花 · Disk Vespers

同一面双曲镜子把一枚玻璃花瓣反射到无数扇越来越小的窗里。《晚祷》以朱红和青绿衬出一簇火焰，《晨祷》用长芦叶围出开阔的绿地，《夜祷》的成对弯月在接缝处合成一道波冠。三张成品均是可放大的独立矢量图。下图为 Chromium 实际打开三张图版后的并排缩印。

![三张窗花图版，依次为暖色火焰、深绿芦苇和靛蓝弯月](evidence/folio.webp)

| 原版 SVG | 中央镜阶、外侧镜阶、直角阶 | 自中央扇形展开的最大层数 | 三角镜室数 |
| --- | --- | ---: | ---: |
| [Vespers · 晚祷](editions/vespers.svg) | 8、3、2 | 16 | 1,504 |
| [Lauds · 晨祷](editions/lauds.svg) | 7、4、2 | 12 | 1,722 |
| [Compline · 夜祷](editions/compline.svg) | 9、3、2 | 15 | 1,602 |

## 刻一张自己的窗

生成 SVG 只需 Python 3.10+ 标准库。以下命令在本目录运行。选择颜料组，调整镜阶、展开深度或切花，把文件交给任意 SVG 查看器。用浏览器打印时可选择适合纸张。

```sh
python3 render.py --edition lauds -o morning.svg
python3 render.py --edition vespers --order 10 --valence 3 --motif lens --depth 8 -o moon.svg
python3 render.py --from-plate moon.svg -o second-impression.svg
cmp moon.svg second-impression.svg
python3 render.py --from-plate moon.svg --depth 0 -o first-ring.svg
```

`--order` 支持 7–10，决定圆心周围的对称重复数。`--valence` 支持 3、4，会改变三角形的边长、邻窗密度和可见的面积。`--motif` 选择 flame、reed 或 lens。`--depth` 支持 0–18；零层保留围绕圆心的首圈。每张输出都内嵌带格式版本的 JSON 配方。重新载入时可以更改个别参数。重制自己的版需保留同版渲染器，元数据不会保存手工编辑过的 SVG 路径。

## 圆盘里的镜子

母三角在单位圆内，三个内角为 π/p、π/2 和 π/q。令 α=π/p、β=π/q，母三角从圆心到直角点的双曲边长满足 cosh(b)=cos(β)/sin(α)，到另一角点的边长满足 cosh(c)=cot(α)cot(β)。双曲长度 d 对应欧氏半径 tanh(d/2)。渲染器将直角点置于实轴。

对于一条以 a、b 为端点的边，变换 T(z)=(z−a)/(1−āz) 把 a 移到圆心，边随之成为直径。先按直径作共轭反射，再用 T 的逆变换移回。每越过一面镜子，图案就改变一次手性。镜边用与单位圆正交的 SVG 圆弧精确绘制；玻璃内部的曲线则先在母室采样，随后逐点经同一等距映射置入目标镜室。

广度优先遍历在一个镜扇内找最短跨边步数，然后用圆心的 2p 个旋转／镜像铺开。层数是到中央镜室集合的最短距离。层数选择底色，完整变换的奇偶性控制窄玻璃片的亮面。镜室按有序的三个角点去重，使用的小数精度随附最大深度测试。近边缘装饰减细，极小镜室保留底色。有限深度使部分边缘仍露出深色底板；导出的区域与无穷数学铺砌之间有明确界线。

## 复印与校对

```sh
python3 probe.py
python3 -m unittest -v
python3 raster.py editions/vespers.svg proof.png --scale 2
```

PNG 校样另需 Linux 的 librsvg、Cairo、GObject 动态库；阅读或生成 SVG 无需这三项。SVG 字体从系统选择，换环境后文字栅格可能不同。已在 Chromium 156 以 760×930 和 390×844 视口打开全部三张，在 librsvg 实际渲染三张图版。最终移动截图的纸面宽 390、高约 477 像素，可用查看器放大注记。[移动端打开的夜祷图](evidence/browser-small.png) · [完整晚祷 PNG](evidence/vespers.png) · [晨祷 PNG](evidence/lauds.png) · [夜祷 PNG](evidence/compline.png)

| 阶段 | 实际改动与检验 |
| --- | --- |
| V0 · 闭合 | 实作反射和标签去重。8、3、2 镜群在 12 步内得到 284 个镜室，三点重建误差约 8.4×10⁻¹⁶。[诊断记录](evidence/v0.txt) |
| V1 · 成套图版 | 从母室曲线、正交圆弧、深度着色到三套版式和独立 SVG 全流程可运行。P09 在看源码前打开三张图。 |
| V2 · 改刻 | 根据盲审重刻夜祷，将与晚祷相似的放射花瓣改为横跨镜线的弯月和宝石，暗玻璃上增加细亮铅线。芦叶的细脉改沿两侧轮廓采样的中线，缩小时撤去。镜扇翻转时也翻转亮面。[独立评审](docs/review-p09.md) |
| V3 · 重印 | 成品嵌入可校验版本配方；加入重印、参数改刻与错误配方拒绝；各版有独立默认层数。实测窄屏时发现图版溢出，修正后全部三张原生 SVG 在 390 像素宽度内显示。三张文件经重印逐字节一致。[七项测试](evidence/geometry-tests.txt) |

这些测试核对三角角度、镜面对合、旋转群关系、与未裁镜扇的 BFS 在深度 12 的最短路径一致、受测最深层的等距性及展开去重，并检查导出、重印和非法输入。原始视觉作品、几何程序和色版均在本目录，无外部素材或在线字体。[四个构图方向、三项实读参照与工具](docs/design.md)
