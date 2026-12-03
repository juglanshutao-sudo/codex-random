# 打烊后，街还开着

给做小志、喜欢深夜散步的读者，也给有一台单面打印机的小型书艺工作坊。将六家店的天色、人和遗物印成一册；任何一条可独自掀起。一天的营业结束后，一位读者可以让灯油铺的月影留在花铺外，也可以把花铺的落叶放在照相馆门口。

- [打开翻页书](index.html)；可直接双击文件，或在本目录运行 `python -m http.server 3211` 后访问 http://localhost:3211 。三组箭头分别改变屋上、柜台、路面，支持键盘 Tab、Enter 和空格。浏览器允许本地存储时会记住上一次组合。
- [下载完整印刷 PDF](editions/night-street.pdf)，A4 纵向、单面、原寸共八页。第 1 页是校准与制作指南，第 2 页是整张封面，第 3–8 页依次为灯油铺、修表间、缝衣店、面包房、照相馆、花铺。可打印整册，也可将现场选定的画面用「保存明信片」带走，成品 180 × 135 mm SVG，含三行文字。
- 在网页上选定组合后，打开「纸本翻叶单」，可保存横向 A6 实寸卡片。从三道都露出 01 的实体册开始，照卡上的店名和张数逐道向左翻。图中浅方格记录已翻过的纸，深方格是现在露出的叶。比如 234 依次翻过 1、2、3 张。[234 实例卡](evidence/v3/paper-route-234.svg)
- 将第 2–8 页裁至 195 × 135 mm。每张母页从书口向左剪两刀，到 15 mm 折线处的小圆点停下，书脊保持连体。三带各高 45 mm。封面与内页压折后正面朝上依次叠齐，在距左边 7.5 mm 的三段订位侧订，翻至左侧的纸条会露出下方同一带的下一叶。封面整张翻起。

## 图和句子怎样换街

每家店各有一张连续立面、柜台前的一位值夜人、石板路上的一件遗物。线刻阴影、雨迹、衣线、瓶沿和橱窗的暖光均为本作原创矢量。上下带都以同一对门柱及横梁收口，图可以横跨不同店名。第一行限定时刻或天气，第二行有自己的行动人，末行另有独立主语；这使读者能改写“谁在何时留下什么”的暗示。[交叉阅读札记](evidence/readings.md)

最难的是同时保留各店轮廓与共同缝口，并让遗物不依赖前一行指定的人名。最大的未知是实际切纸和侧订后不同纸张的手感。PDF、叶序、版边、校准线、屏幕拼缝已有数字检查，尚无实物打样和读者访谈。100 mm 线请用实体直尺先量，打印机设置决定最终尺寸。

## 工程和验收

阅读和印刷使用成品即可。重制需要 Python 3、Playwright、Chromium 和系统中文字体（建议 Noto Serif/Sans CJK SC）。构建使用本机字体，印刷 PDF 内嵌字形。验证另需 PyMuPDF 与 Pillow。Chromium 路径可通过 `CHROMIUM` 指定。

```sh
python tests/v0.py
python src/build.py
python tests/check.py /tmp/night-street-check
```

[src/stories.py](src/stories.py) 包含十八行诗与各带题签，[src/illustrate.py](src/illustrate.py) 绘制十八幅版面，[src/build.py](src/build.py) 组合网页和印刷母页。[印刷母版 HTML](editions/masters.html) 可单独离线打开。[阶段记录](evidence/stages.md) 与 [V0 证伪条件及四案选择](evidence/v0-plan.md) 记录取舍。

## 参照与差距

以下三份资料由本批前期研究者实际查阅，本作者依据其研究摘记确定纸本结构与测试范围。

- 美国国会图书馆的分叶童书编目列出横切图像组合的纸书类型。这里沿用两道横向裁线将同一开本分成三带，增加十八行微叙事。馆藏所涵盖的立体、活动装帧经验远广于这一种侧订形式。[Toy and Movables, C96 §6](https://www.loc.gov/aba/publications/FreeCYAC/C-96-Toy-and-Movables.pdf#page=6)
- 索菲亚王后博物馆展览以奎诺的逐行纸条呈现组合阅读。这里将句法槽压成三拍，让变动可从画中直接看见；没有十四行诗的韵律约束和篇幅。[I Am Also Not a Book](https://recursos.museoreinasofia.es/Exposiciones/i_am_also_not_a_book_ingles.pdf#page=2)
- L’Atelier GLMP 从原版和手稿讨论翻条困难及弱组合。本作保留实际裁点、固定订根并抽读 12 个跨页；还缺装订师的实物材料试验。[GLMP 装帧研究](https://atelierglmp.com/en/cmmparticle.html)

同库《浴场熄灯以后》借光栅显隐，《伞骨下的四时》按时间编排视差；近邻 crease-choir--ad33--p12 以三扇纸门的开合叠覆固定地图。这里同一位置有六种图文可供替换，216 种三带结果都能作为连续街景被读、被保存，并由一本独立可侧订的印刷册实现。

V2 修复桌面读屏遗漏诗句，复核宽/窄辅助树和 162 换页场景。V3 把虚拟组合映射为实物翻叶次序和 A6 卡片。与逐行分条的奎诺作品相较，这里另制作一份从闭合原册复现混合页的读者记录；与 GLMP 关于翻条净空的研究对应，第一张制作指南新增书脊与裁缝停点的放大图。 [V3 验证](evidence/v3-check.txt) · [最终桌面](evidence/v3/desktop.png) · [窄屏](evidence/v3/mobile.png) · [制作指引](evidence/v3/assembly.png)
