# 需求、参照与互读记录

以下资料于 2026-12-01 UTC 实际读取。需求依据为公开成像工作流程；没有进行用户访谈或统计市场规模。

**需求证据。** Theresa Swayne 为 Columbia 显微成像平台撰写的教程记录了按通道创建、命名和保存 ROI、取 AND、分别测量交集和两个原选区、再除以各自总量的流程。该工作流程明确需要面积、来源标签以及不同分母。本项目推断，多份已确定的矩形或多边形需要重复核对时，一张可回查全部来源的标签图可以减少手工组合。对应收益尚未做计时实地试验。该教程许可为 CC BY-NC 3.0，本项目仅引用事实与链接。[原教程](https://columbiauniversity.atlassian.net/wiki/spaces/csm/pages/99779066/Quantifying+colocalization+by+fractional+area+or+integrated+intensity+using+ImageJ+or+Fiji)

| 参照成果 | 实际读取与比较 | 本项目差距及取舍 |
| --- | --- | --- |
| ImageJ 1.x ROI Manager / RoiDecoder | 手册 30.14.5 明确支持 ROI、ZIP 重打开与 AND/OR/XOR；源码确认坐标块、坐标回绕、扩展头 UTF-16 名字与栈位置。实际通过其编码器产生夹具，通过其解码器及 Opener 重开导出 TIFF。 | ImageJ 能处理更多几何、图像强度、物理标定及逐层显示。本工具保留每像素完整参与者，固定并公开中心采样约定。样本 108 像素中与原生 contains 有 7 个右斜边差异。 [手册](https://imagej.net/ij/docs/guide/146-30.html) · [解码器](https://imagej.net/ij/developer/source/ij/io/RoiDecoder.java.html) |
| Christoph Gohlke 的 roifile | 实际阅读 frombytes、整数坐标消歧、浮点坐标块、ZIP 和 UTF-16 解码。用 2026.11.6 与 NumPy 运行 roiread，核对四个 ROI 的几何类型、名字、边界。[原始输出](roifile.txt) | roifile 有格式读写、绘图和 TIFF 内嵌 ROI 等能力。选区覆片集中于标签与重叠审计，只处理明确支持的几何。其公开源码是 BSD-3-Clause，未复制或捆绑代码。 [roifile](https://github.com/cgohlke/roifile) |
| Ben Nanes 的 Slide Set / Region Overlap | 实际读取 1.6.1 文档。它接收两个同长度集合并逐对比较，输出 Overlap、A Outside B、B Outside A。页面将 Overlap 的像素描述为 union，标题与描述存在歧义，未把它作为交集金标准。 | 本工具对一个集合内任意深度给出组合和来源，现阶段没有配对表的独立输入与统计流水线界面。该文档标注版权保留，仅作设计比对。 [Region Overlap](https://b.nanes.org/slideset/docs/plugins/regionoverlap.html) |

ImageJ 1.54p 仅用于生成或独立互读样例，项目未再分发其 JAR 或源码。对照程序、双重命名、负坐标、L 形轮廓以及被裁切视野均为原创。重建及互读命令在项目根目录执行，须准备 Java 11+ JDK 和本地 ImageJ JAR。

```sh
java -Djava.awt.headless=true -cp /path/to/ij-1.54p.jar examples/MakeRoiSet.java /tmp/roi-sample
java -Djava.awt.headless=true -cp /path/to/ij-1.54p.jar evidence/CheckImageJ.java examples/RoiSet.zip examples/result/labels.tif
```

实测 JAR SHA-256 为 `2e1a09961dfb41cee66ddc821b2577a41a072566ce45a49bae69267099741e20`。[ImageJ 1.54p](https://repo.maven.apache.org/maven2/net/imagej/ij/1.54p/)
