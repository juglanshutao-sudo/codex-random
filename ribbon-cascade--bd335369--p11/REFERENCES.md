# 参照和材料

| 来源 | 实际核读的内容 | 作品中的取舍 |
|---|---|---|
| [Jacob’s ladder (toy)](https://en.wikipedia.org/wiki/Jacob%27s_ladder_(toy)) 与 [FLEET 纸板制作示范](https://archive.fleet.org.au/blog/falling-blocks/) | 纸板示范以两外带和一中带反向起头，盖片后折回；握住首板，在允许方向触发。 | 模板采用两半板夹持三根连续带。将每个端点及禁止着胶的板间跨度落实到 5、33、61 mm 三个横坐标。 |
| [Glencross 与 Murta，A Virtual Jacob’s Ladder，1999](https://gc2011.graphicon.ru/html/1999/Simulation_Modeling_Animation/Glencross_Murta.pdf) | 图 3、5 和正反铰转换说明表明，两块板有接触换边的中间状态。沿梯的半圈方向交替，带所在的可见面会变化。 | 采用平面运动与接触换边。固定面片朝向后计算两个端态，选择下一板侧立时读当前板；该文的力学求解器、动态多波与碰撞求解均未移植。 |
| [US5628670A，图 2/3 及说明](https://patents.google.com/patent/US5628670A/en) | 图示说明连续三根带穿行于各板的两片夹层内，板间部分保持自由。 | 在制作页画出内面实色胶区与板间虚线，外部图案不承担粘结。采用平整纸板与纸胶，未采用模压塑件。 |
| [Bruno Munari，Nella notte buia，Corraini](https://corraini.com/en/products/nella-notte-buia) | 出版资料说明以模切页和不同纸张构成穿行的阅读经验。 | 蓝手套承担跨面追踪，街景用同一扇窗的边框定位。本作使用可反复翻动的板件。 |
| [驹形克己，Little Eyes ① First Look，ONE STROKE](https://www.one-stroke.co.jp/product-page/first-look?lang=en) 与 [法国国家图书馆作品书目](https://cnlj.bnf.fr/sites/default/files/bibliographies/DOSSIER_628.pdf) | 工作室列出 12 张 13 cm 方卡。书目描述简单几何形色经开合呈现。 | 用一只轮廓鲜明的手套与一只伸出的手在同一窗景形成两套因果线索，每个图面均重新绘制。 |

十二幅图、窗边绳索、花叶、鸽子、篮子、手和手套均出自本目录的矢量路径；正文和两条故事为项目原创。外部作品未复制入包。运行时使用设备本地字体。重建时所用 Noto CJK 为 SIL Open Font License 1.1，Chromium 采用 BSD 类许可及其第三方声明，Playwright 为 Apache-2.0，PyMuPDF 为 AGPL-3.0 或商业许可，Pillow 为 HPND 类许可。依赖包未随项目分发。PyMuPDF 只用于验收和栅格化，不参与网页运行。

## 可打印 PDF 中的字体

使用 pdffonts 核查随附 PDF，嵌入的子集包含Noto Sans CJK SC 常规与粗体，以及 Noto Serif CJK SC 粗体。网页依赖设备字体。以下保留生成环境所用 Debian 字体包的版权和许可原文。

- [fonts-noto-cjk](licenses/fonts-noto-cjk.txt)
