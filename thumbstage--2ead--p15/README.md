# 第三个拇指印 · Thumbstage

一本可以表演三次的无字翻书。上握点放出管口里的一滴水，中握点放进三只排队入场的朱鹭，下握点让月亮独自爬下扶梯。三场戏共用同一座空泳池，水泥跳台、栏杆、格栅与泳道的视线保持固定。画面和裁口都由本项目原创。

## 今晚的第一场

用现代浏览器打开 [index.html](index.html)。也可在项目目录运行 `python -m http.server 8015`，访问 `http://localhost:8015`。页面、字体回退、24 张原画和数据均可离线使用。

1. 点书口「上」，按「松页表演」。管口放开水线，它在第六幕卷成浪，在第八幕消失于排水口。
2. 点书口「中」或「下」换握法。点图页下沿的「放大本幕」可看当幕动作，特别适合在手机上看朱鹭的步态。每场都由第一幕开始。播放中可暂停，最后一幕可重放。点缩略图或前后箭头可逐幕看；键盘可用 Tab 移至控件，Enter 或空格操作。
3. 点「叶序」查看 00–24 的真实露页关系。用 [A4 纸样](print.html) 打印，或使用同版[四页矢量 PDF](thumbstage-a4.pdf)。单面、A4、100% 原大、关闭页眉页脚。前 3 张各放 8 幅画，第 4 张放前导叶和装订说明。请先用尺核对纸样底部的 50 mm 标线。

## 先试一张纸

打开[试握书口](practice.html)。上档第一轮尝试选 00，看见刚抬起的叶与右侧露出的 01 有何区别。第二轮带起 01、02、03 后会看见 04。换中档或下档重新从前导叶开始；选择「全册」可把每场八个开口逐个查完。

准备实际装订时，先单面打印[一张原大七叶试片](thumbstage-sample-a4.pdf)，也可打开[浏览器试片纸样](sample.html)。只印这张 A4；相同尺寸的 00–06 使用单色线稿，末叶 06 没有凸台。按右下说明裁切，先临时夹住左侧。把三档各翻两次，应见上档 01 / 04、中档 02 / 05、下档 03 / 06。印前实测的 50 mm 标线是 49.9992 mm，纸面请自己用尺再量一次。

如上档第一次出现 02，可在[试握练习](practice.html?mode=swapped)重现 01 与 02 倒序的情形，并同时检查另外两档。沿实物顺序核对，再点「重新排成 00 至 06」对照正确叠序。仅凭一次翻错不能确定原因，若号码顺序正确，再检查书脊朝向、档位高度及多余纸边。数字模型能验证相交位置与叶序，摩擦和纸张回弹仍需在手上判断。

## 装订和手感

每叶最高 60 mm，书身宽 86 mm，握点伸到 94 mm。实线裁切，左边 5 mm 留作装订。全部图面朝上、字头同向，00 置顶，依序叠到 24，左侧夹紧。上、中、下握点距顶边 11、30、49 mm。按同一高度从前向后向左翻，每次将短页一起带至下一枚同高凸台，抬起该凸台，露出右侧下一张正面。例如上档第一次抬起 00 看 01，再带起 01 至 03 看 04。最后一叶没有凸台。第 4 张纸上有三组完整清单。

裁口深度差为 8 mm，凸台高 12 mm。数字试片允许拇指落在凸台中心上下 4 mm；实际纸张摩擦、克重及装订松紧会影响手感。本次交付核对了数字几何和浏览器的实际分页；实体裁制与连续松页尚待实物试验。

## 参照与具体距离

| 参照 | 本册采用的经验 | 本册和实物的差距 |
| --- | --- | --- |
| [Met 馆员研究 The Transforming Book](https://www.metmuseum.org/perspectives/library-blow-book) | 相同图像母题靠反复表演变形。三场都保留同一泳池中四个建筑锚点。 | 馆藏可直接观察书口磨损与装订痕迹，本册仅有数字回读。 |
| [Senate House Library 的 Ambigué Magique](https://www.london.ac.uk/news-events/news/senate-house-library-acquires-ambigue-magique-rare-magicians-blow-book-1775) | 七组及空白页以切口触感索引。采用高低分档并用裁口几何恢复阅读顺序。 | 本册三档；8 mm 级差及边界容错属于为小开本设置的工程参数。 |
| [Met 藏 Blow Book](https://www.metmuseum.org/art/collection/search/350109) | 同一本书经过几轮翻演，图面依次呈现不同状态。每次换握点从开场重演。 | 馆藏在空白、线画、彩图之间转换；本册在固定机位中切换三条各自有结尾的动作。 |

面向想把魔术书结构讲给人看的读者、纸艺活动带领者及无字书作者。上述馆藏支持“以连续翻演体现机构”的体验依据；实际观众是否能仅凭裁口流畅操作，尚未做人体或印刷实验。

## 源码、验证与材料

- `src/illustrate.py` 画建筑、朱鹭姿势、八条水形和八个月位，`src/binding.py` 定义装订、`src/build.py` 导出 24 张独立 SVG 及同图可打印纸样。重新生成只需 Python 3 标准库，通过 `python src/build.py` 完成。无外部插图、字体文件或 CDN。
- `python proofs/v0/prototype.py` 重做编号实体模型。浏览器验证使用 Python Playwright、系统 Chromium 与回环 HTTP，运行 `python tests/browser.py` 可生成截图、自动操作记录及真实的四页 PDF；可用 `--chromium PATH` 指定浏览器。
- `python tests/printproof.py` 使用 PyMuPDF 解析导出的 PDF 中的裁线、版心、右侧图号及尺标。结果和实际印张缩图保存在 `evidence/`。
- `python tests/practice.py` 操作进阶试握、错装及复位，在两种屏幕输出每轮记录和实图。运行 `python tests/browser.py` 后，再用 `python tests/sampleproof.py` 校验一页 PDF 的七张裁形、标尺、灰阶、正确及错装露页。两项浏览器测试都仅需本地回环端口。
- [独立评审](reviews/independent.md)、[试片印张](evidence/sample-sheet.png)、[小屏动作放大](evidence/bird-detail-mobile.png)、[错装排查实屏](evidence/wrong-binding-mobile.png)。
- [设计与四个原型方向](DESIGN.md)、[阶段记录](STAGES.md)。使用 Codex Designer 原生版和其设计方法、wish-toolkit 及纸面布局示例，读取于 2026-12-03；实际验证用本机 Playwright 和 Chromium。源码及图形均随本项目提供，未引入有第三方再分发条款的素材。

## 发布与独立复验

[独立审查与修正记录](reviews/independent.md) · [可直接查看的成果](thumbstage-sample-a4.pdf) · [三项参照及选题依据](../_lab/batches/20261202-2ead8e54c8/briefs/P15.json)

PDF 使用系统 Noto CJK 字形子集，字体采用 SIL Open Font License 1.1，允许嵌入文档。[Noto CJK](https://github.com/notofonts/noto-cjk)

本项目的最终源码、数据和实测记录与提交 `c132e2481504` 对应。各阶段清单保留当时版本的指纹，发布后的归档文件可用[整包校验](../_lab/batches/20261202-2ead8e54c8/verification/)核对。
