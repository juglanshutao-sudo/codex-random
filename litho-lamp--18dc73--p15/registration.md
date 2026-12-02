# 立项与参照

登记项 20261202-18dc73-P15 属于 D 类数字制造。对小型打印工作室，一批耗材和一套灯具所能呈现的明暗范围，直接决定原图哪些部位会丢失细节。工作目标是提供可换材料标定的反演制版、可在常规 STL 软件中打开的实体，以及对超出标定范围的定量说明。

| 实际查阅的材料 | 对项目的作用 | 此版的差距 |
|---|---|---|
| Yuan 与 Bourell，《Additive Manufacturing of Optically Translucent Parts》，摘要、光学模型与成形方向讨论。论文实测不同材料，并指出光的波长和制作方向影响表现。[论文](https://utw10945.utweb.utexas.edu/sites/default/files/2014-069-Yuan.pdf) | 工作室需要实测自己材料的透光曲线，设计采用测点间插值，保留标定端点可达范围。 | 本例只用合成单色测点。尚无材料、波段或方向的实物试验。 |
| FreeCAD Lithophane，查看图像到浮雕网格、STL 导出、层高与喷嘴设置。[项目文档](https://github.com/furti/FreeCAD-Lithophane) | 按毫米控制采样间距，提供可选层高量化，并使用独立软件回读 STL。 | 本版限平板，网格分辨率由 PGM 输入决定，未实现图形建模与布尔编辑。 |
| Filament Calibration，查看先打印同材质阶梯、用实际灯具寻找过亮及过暗区域的流程。[阶梯标定](https://www.3d-lithophane.com/filament.php) | 交付七阶实体，允许录入实际信号及开灯、遮光两个参考，报告两端裁切像素数。 | 同一拍摄/照明布置需制作者保持，图像 ROI 由制作者读取。 |
| Netpbm，核对 PGM 的 P2/P5、16 位大端顺序和 BT.709 灰度传递，以及线性变体。[PGM 规范](https://netpbm.sourceforge.net/doc/pgm.html) | 对标准 PGM 序值先做逆传递，线性测量图可显式选择 linear。 | 每次只接受一张灰度图，其他编码先转换。 |
| ItsLitho，查看实体内部填充以及先试印校准片的建议。[切片参数指南](https://itslitho.com/itslitho-blog/slicer-settings-for-lithophanes-tweaking-to-perfection/) | 强调试片和最终件保持一致的材料、方向、密实结构及测量光路。 | 此版输出几何，不预设某台设备的可打印精度。 |
