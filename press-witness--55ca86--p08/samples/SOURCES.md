# 样本及许可

## OpenPrinting

发行时原样复制 a4-portrait-vector-color.pdf。2026-12-02 获取，SHA-256 是 fd426fbe9a782361615f524a5b975b55291cb34c2990664f496dd0b162a7d7e1，42,041 字节。上游源文件由 Inkscape 生成，包含直尺、文字和彩色 CIE 色度图。PDF 中保留原始字体和位图子对象。随附原版 LICENSE、NOTICE、UPSTREAM-README.md 和上游 source/ 中三份附加许可。OpenPrinting 项目为 Apache-2.0，图中 CIExy1931 图源作者 Sakurambo，CC BY-SA 3.0，随文件保留归属。[样本](https://github.com/OpenPrinting/sample-files/blob/main/pdf/a4-portrait-vector-color.pdf) · [项目说明及素材归属](https://github.com/OpenPrinting/sample-files) · [图形许可](https://creativecommons.org/licenses/by-sa/3.0/)

演示中的 OpenPrinting TIFF 和 proof.png 是该页经 Ghostscript 分色、缩放后生成的派生物，附原作署名。含 CIExy1931 图的派生图遵守其 CC BY-SA 3.0 条款。样本中的页面外观用于设备测试，分版文件用于核验本次渲染。另置的 job.json 为本项目拟定的 A4、3 mm 出血收件要求。

## 双色控制版

全部 PDF 图形指令、测试工作单和生成程序为本项目编写。PDF 使用嵌入的 FOGRA39L Coated 打印机 ICC，原始拷贝取自 TeX Live colorprofiles 20181105，作者与 Zlib 声明见同目录 ICC-UPSTREAM-README。Peter Selinger 于 2018 年从 XML 生成该 ICC，并就其自身权利作出放弃声明。ICC 未作修改。原始 ICC 与文件中嵌入的配置可对照 SHA-256。[上游说明及授权](https://mirrors.ctan.org/support/colorprofiles/README)

## 外部参照

GWG 测试套件的 ReadMes 限制商业使用。本发行保留对照方法和网址。源码、工作单和自绘控制标记采用本项目根目录 Apache-2.0 LICENSE。[GWG 测试与说明](https://gwg.org/resources/ghent-pdf-output-suite/)

V3 的 samples/paint/image-pattern.pdf 与 masked.pdf 由 tools/paint_control.py 创建。2×2 灰阶样本、轴向渐变、平铺图案和验证用蒙版均为项目原创，复用同一份已署名的 FOGRA39L ICC。
