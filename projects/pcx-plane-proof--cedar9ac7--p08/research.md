# 保存核验任务与验收约定

负责人 P08，登记 9f11beb，第 8 项。国会图书馆把 PCX 列入其静态图像格式描述，指出压缩、位面和多种调色机制会影响呈现。迁移旧文件时，即使像素输出看似正常，编目人员仍需要知道颜色来自文件的哪几个字节，才能交叉核验转换结果。这里提供可复用的命令行解码与物理证据，不假设已有馆方用户访谈。[LoC FDD000585](https://www.loc.gov/preservation/digital/formats/fdd/fdd000585.shtml)

|实际查阅或使用的参照|抽取的能力|本项目验收|
|---|---|---|
|ZSoft Technical Reference Manual rev. 5，阅读头字段表和扫描行说明|一行大小为平面数乘声明步长。游程可跨平面但每行必须结束|同一游程能为不同平面供值，边界违规给出物理位置。[原文](https://techheap.packetizer.com/compression/graphics/pcxfmt.html)|
|Pillow，阅读 PcxImagePlugin 和上游 test_file_pcx.py，取得 12.0.0 标签的三件样本|相容奇数步长、盒子起点、四平面序数|复算上游样本的所有 RGB，并追溯索引 3。[测试](https://github.com/python-pillow/Pillow/blob/12.0.0/Tests/test_file_pcx.py)|
|FFmpeg PCX 解码器，独立进程解码为裸 RGB24|独立逐像素对拍，不依靠自家编码器顺序正确|实际静态图片与裸帧完全一致并记录 SHA-256。[源码](https://github.com/FFmpeg/FFmpeg/blob/n7.1/libavcodec/pcx.c)|
|ImageMagick PCX 编解码器|从不同工具链读取真实输入，隔离调色板、RGB 与编码器偏差|实际运行跨实现复核。[源码](https://github.com/ImageMagick/ImageMagick/blob/main/coders/pcx.c)|

V0 先核查红色像素的四个平面和头表三个物理字节。V1 接受本地坐标和单页文件，输出检查摘要、RGB PPM、物理编码片段及颜色来源。截断文件、越界游程与不明调色表须明确拒绝；索引与 RGB 真彩需分别核准。V2 按独立审查证据修正。V3 从像素查询拓展为从磁盘字节反查所影响的像素和平面填充，检验一段游程覆盖多种区域的情形。标准库实现；Pillow、FFmpeg、ImageMagick 用于复核。
