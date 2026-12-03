# P12｜末班车从书里开过 · 独立产品验收

评审者 visual_systems_review，未参与实现。先完成[图片盲审](visual.md)，随后从 3a0975c7 的项目子树解包。三窗数字预演、按比例印张与设计视线通过核验。未实际打印、折装，也未测量纸厚、胶变形和实际观看距离。

## 三扇窗和装配

在 Chromium 156 的 360 px 触屏窗口依次选择送站者、车内人及守灯人。把眼位从 −3 移到 +3 mm 时，最前景保持原位，后墙在封面坐标中横移 2.927 mm。每次进入侧视均出现两个书脊共 20 个折面，返回保留所选窗和眼位。刷新回到第一窗。从页面下载并重新打开完整五页 A4 PDF。

从 PDF 的描边提取前五张的十五个剪空轮廓，从后墙文字实际字框提取三句终章。逐一把字框内十五个采样点投到各层。三窗均取眼位横偏 −3、0、+3 mm，纵偏 −2、0、+2 mm，层距取 7.5、8、8.5 mm。3,645 条射线全部按预期：本窗文字样点通过五层，相邻窗文字样点受挡。口径与文字位置来自交付 PDF，独立探针未调用作者的几何函数。六片印刷外框均为约 180 × 88 mm；第 1 页标尺实测 49.999 mm，第 5 页俯视定位图横宽 179.997 mm。端点、书脊长短和限长带在纸面有对应的图示。[独立探针](product/check.py) · [原始输出](product/results.txt)

## 馆藏与制作参照

- Columbia 对 Davidson 的实物著录了五层镂空、侧边手工风琴折和六面板。本册展开侧视可逐层辨认，打印件补足左右侧褶、定位图和顶带。实物耐折与手粘精度尚无试作证据。[Columbia 馆藏](https://online-exhibitions.library.columbia.edu/exhibits/show/novelties/item/6658)
- V&A 的 Clare Bryan 教程以可下载模板引导剪装。从本册首页能取得完整印张，读者可先用 50 mm 线排除打印缩放，再按页码裁片。初次装配耗时尚待真人记录。[V&A 教程](https://www.vam.ac.uk/articles/make-your-own-paper-peepshow)
- Barton 的《Tunnel Map》以九张折叠相连的镂空圆盘引出连续风景；本项目在同一组矩形片上给三个横向站位设置各自的文本，数字核验覆盖了三者相互遮挡的条件。[犹他大学 Rare Books](https://lib.utah.edu/collections/rarebooks/exhibits/past/TunnelVision.php)
