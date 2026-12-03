# 巷口最后一张年画

鱼灯垂在两间店的檐口。下排是同一个系头巾的摊主：举起“春”字招客，把鱼灯从钩上取下来，俯身卷起最后一张纸，最后提篮走过上闩的门。每加一层墨，多看见一个时刻。

![四墨年画成品](edition/impressions/4.png)

[打开横向 A4 打印版](edition/last-market.pdf) · [四张阶段套印](evidence/four-pulls.png) · [四张单版试印](evidence/four-proofs.png)

## 看一块版如何印完

从上到下、从左到右看两张对照图。第一道藤黄里，摊主站在柜台后招手，另外三格各是一整块平色。第二道朱墨让下一格显出空钩与托鱼的双手；赭墨揭出案上的卷边和压纸的人，靛墨最后落到关好的门和走开的脚上。上排是同一个巷口的近景。下排并列的四个动作都刻在这块版上。

单版留样展示本轮还能着墨的面积，阶段套印则把前几次印在同一张纸上。三幅刻痕图以白色标出刚削去的部分。

| 印次 | 当前版态与墨 | 单色留样 | 阶段套印 | 新增刻痕 |
|---|---|---|---|---|
| 一 | [藤黄凸面](edition/blocks/1.png) | [样](edition/proofs/1.png) | [印](edition/impressions/1.png) | 从整面起版 |
| 二 | [朱砂凸面](edition/blocks/2.png) | [样](edition/proofs/2.png) | [印](edition/impressions/2.png) | [一至二](edition/cuts/1-to-2.png) |
| 三 | [赭石凸面](edition/blocks/3.png) | [样](edition/proofs/3.png) | [印](edition/impressions/3.png) | [二至三](edition/cuts/2-to-3.png) |
| 四 | [靛青凸面](edition/blocks/4.png) | [样](edition/proofs/4.png) | [终印](edition/impressions/4.png) | [三至四](edition/cuts/3-to-4.png) |

四角十字属于同一块版，印次间位置固定。PDF 为单页，按“实际大小”在 A4 横向纸上打印。画纸区域宽 243.84 毫米、高 152.4 毫米，内嵌 2880 × 1800 原图，物理分辨率为 300 ppi。纸色已随作品印入。这里只检查了 PDF 页面、内嵌图像与栅格化预览，纸张吸墨和实体对位仍待试印。

## 从源码复印

本项目使用 Python 3.12。首次配置可安装以下依赖，安装后渲染无需联网、字体或外部素材。下载包中已附可直接打开的 PNG 和 PDF。

```bash
python -m pip install -r requirements.txt
python -B print.py render --out reproduction
python -B print.py verify --out reproduction
python -B -m unittest discover -s tests -v
```

渲染器默认印制三级分辨率。用 `--scale 1` 可快速印一张 960 × 600 小样。使用 `--inks FILE` 可以指定纸色和四个墨色，文件格式见 [inks.json](inks.json)。验证自选墨色时传入同一文件。默认命令会在脚本旁的 `edition` 读写，指定新输出目录可保留原版。原创画稿包含[鱼灯与店面](src/drawing.py)和[四个连续动作](src/stories.py)。人物、器物、刀纹与“春”“休”二字均用自绘轮廓组成。

画稿给每处标明最后一次可着墨的印次。[印制器](src/press.py) 从整块凸面起步，每一步只在当前凸面内取走一组点，再将剩余凸面分别印到空白样纸和正式印纸。使用不透明平涂模型，墨色共四种，另有一种纸色。数字文件保留并展示各版态，人可回看各次留样。

## 验收与读图

默认尺寸的四态凸面像素依次为 **3,420,055、2,670,200、1,750,538、910,310**。逐点核验表明，连续三次刻除量均为正，后态向已削区域回填的像素数均为零。四张单色印、四张叠印、三个刻除差集和成品 PDF 均已独立读回比较。三处坐标的旧色一直保留到末印。四角定位点与所有数值可在 [印制记录](edition/measurements.json) 中查到。[复核记录](evidence/verified.json) · [异常样本测试](evidence/test-run.txt)

PDF 校验会读取每张嵌图的像素和物理尺寸，再把整页按本次画纸的实有分辨率栅格化，对照独立重建的纸白边框与成品。四个输出倍率均能接受白边上的白色标记、拒绝盖白的整页；局部遮挡另有单元测试。[原评审反例复跑](evidence/v2/after-overlay.json) · [四个倍率记录](evidence/v2/scales.json)

[旧版四次套印](evidence/v3/before-four-pulls.png)中的人物动作一直在同一位置，第一轮独立代理盲审能按明暗排序，无法从中辨出先后动作。新版下排四个区域的初次显影分别发生在一至四印，在此前的阶段各区域内部都只有一种颜色。[新版四次套印](evidence/four-pulls.png) · [逐区原始计数](evidence/v3/bay-coverage.json)

无题签盲排目标为四名观众中至少三人排对图序，并指出一处具体动作变化。正式人类观众仍为 **0/4**。可把[新版乱序样张](evidence/blind.png)单独给观众看，分别记下排序与对动作的原话。代理复验由独立评审保存；程序统计只说明图形在何时出现。阶段记录见 [ITERATIONS.md](ITERATIONS.md)。

## 工艺参照与差距

- 毕加索《灯下静物》用同一块油毡继续刻除并逐色重印。本作把这一限制落实为每一刀只能移走剩余凸面的像素。数字试印可以从稿本起版重做，实体原版在每次削去后无法重印先前版态。[克利夫兰艺术博物馆藏品页](https://www.clevelandart.org/art/1984.61)
- Baumann 的《Summer Clouds》展出木版、分色样、渐进套印样。本作为每次削减各留一张空白纸单色样和一张逐色套印样。Baumann 的多版工艺允许各版分别保存。[克利夫兰艺术博物馆《Colorful Cuts》](https://www.clevelandart.org/articles/colorful-cuts)
- 蒙克《孤独者》将木版沿人物和海岸轮廓锯成拼块，并利用天然木纹。本作在竹帘上横走刀、鱼鳞上弧走刀、湿路上平挑刀，纹理来自所画方向，未模拟真实木材的纤维。[Wallraf-Richartz-Museum 藏品说明](https://www.wallraf.museum/en/collections/prints-drawings/masterpieces/edvard-munch-the-lonely-ones/)

同库参照 `ink-subsets` 和 `overprint-studio` 的独立墨版可切换，`tide-press` 可按参数重新生成。此件把失去凸面、保留旧墨和同纸累积作为观看顺序。博物馆资料仅作工艺依据，画面全部由源码生成。

## 权利与依赖

原创图像与项目代码随项目交付，项目未另行声明开放再许可。Pillow 13.0.0 使用 MIT-CMU 许可证，PyMuPDF 1.26.6 使用 GNU AGPLv3 或 Artifex 商业许可。仓库提供依赖清单，未打包它们的二进制程序。外部工艺资料及馆藏图片依各原站权利说明，本项目未转用其图像。[Pillow 许可证](https://pillow.readthedocs.io/en/stable/about.html#license) · [PyMuPDF 许可](https://pymupdf.readthedocs.io/en/latest/about.html#license-and-copyright)
