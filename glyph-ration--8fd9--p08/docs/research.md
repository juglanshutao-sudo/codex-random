# 资料、设计约定与验收

目标是让使用单色显示屏的固件作者在转换字库、烧录固件之前发现文案问题。验收使用真实 BDF、UTF-8 输入、可保存的屏幕位图以及另一套字体引擎。最容易造成误判的是基线方向、负边距和字节尾补零。V0 专门设置了跨字节且行进明显小于字形宽度的探针。

1. 查阅 Adobe BDF 2.2 第 3 节 Individual Glyph Information 与第 4 节例 1。DWIDTH 给定像素行进，BBX 给定相对原点的左下角；位图自上往下逐行存放，右边补齐字节。设屏幕基线为 b，BBX 高 h，纵偏移 y，则第一行应绘于 b−h−y。由此设计了自编探针 tests/offset.bdf。[原规范](https://adobe-type-tools.github.io/font-tech-notes/pdfs/5005.BDF_Spec.pdf)
2. 查阅 FreeType Tutorial II 的 Glyph Metrics，并实际用本机 FreeType 2.13.3 加载 BDF。独立复验从其 glyph slot 读取 bitmap、pitch、bitmap_left、bitmap_top 与 26.6 定点 advance。复验程序不导入本工具的字体解析、位图计算或坐标函数。[FreeType 教程](https://freetype.org/freetype2/docs/tutorial/step2.html)
3. 查阅 U8g2 的 drawUTF8 参考及 Arduino 分页 HelloWorld 例程，确认单色屏作者选择字体、指定基线、向显示缓冲区画文案的操作。文档分别描述绘制后的光标位置和可见宽度。示例从其例程采用短句 Hello World!，设备尺寸、所选字体、其余文案均为本项目的检查场景。这里检查转换前 BDF，固件若裁剪了字符子集需用对应子集重新点验。[drawUTF8](https://github.com/olikraus/u8g2/wiki/u8g2reference#drawutf8) · [Arduino 示例](https://github.com/olikraus/u8g2/blob/master/sys/arduino/u8g2_page_buffer/HelloWorld/HelloWorld.ino)
4. 从 X.Org 发布包 font-misc-misc-1.1.3.tar.xz 原样提取 5x7.bdf 和 COPYING。字库有 1848 个条目，自述 ISO10646-1，ascent 6、descent 1。压缩包 SHA-256 为 79abe361f58bb21ade9f565898e486300ce1cc621d5285bec26e14b6a8618fed，字库为 57197fb80351bd95d00110eb710158706cca883f517bdf3c4db373332ef894ca。保留了原始版权头。[X.Org 源文件包](https://www.x.org/releases/individual/font/font-misc-misc-1.1.3.tar.xz)

验收条件为找到两处中文缺字的确切位置、区分 60 px 行进与首行 58 px 墨迹边界、读回 JSON 复原二值图、独立渲染逐点相同，以及替换文案后严格检查通过。交付以 CLI、原始输入和校样为准。
