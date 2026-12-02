# P08 独立使用与几何审查

审查任务 `/root/review_lit`，V1 `420262846f1484efc246faccea175415cbc627ee`。阅读批次章程及 P08 原始需求记录，核对了实际反馈的重复层位和入口排序案例。以 `git diff --name-only <提交> -- <项目目录>` 确认源码、文档及夹具与提交一致，另有项目状态元数据。离线运行环境为 Linux、PythonSlicer 3.12.10、pydicom 3.0.2。工具审计单帧经典 CT/MR 的空间元数据，材料的结论局限于数据导入和几何交付检查。[ITK 反馈](https://discourse.itk.org/t/how-to-handle-duplicte-dicom-slices-using-simpleitk/3224) · [Slicer 工单](https://github.com/Slicer/Slicer/issues/7730)

分别执行 `./python-env sliceplane.py examples/regular --expected-mm 2 -o /tmp/review_lit/p08-regular.json` 及同参数的 `examples/shifted`，再用独立 JSON 读取器打开磁盘结果。前者退出 0，按几何坐标的有序文件是 z、a、m，平面为 [0,2,4] mm，面内位移均为零。后者退出 1，同位组保留 b、c，两步层距为 [2,4]，最大面内位移为 [0.25,0.5] mm。另将 pydicom 发布样本 `CT_small.dcm` 输入单独的新进程，真实文件被读为一个平面、零个拒绝、状态 insufficient；单层无法估计中心间距。DICOM 的 IPP 定义指向首像素中心；程序投影首像素位置，向量分解和上述两组判定一致。[DICOM PS3.3 C.7.6.2](https://dicom.nema.org/medical/dicom/2023a/output/chtml/part03/sect_C.7.6.2.html)

**中等问题 A08，V1 待复验，负责人 P08。** 独立从附带 CT 文件生成两份具有独立 SOPInstanceUID 的 Part 10 文件，设置 Rows=1、Columns=2、PixelSpacing=[0,0.7]、IOP=[1,0,0,0,1,0]，IPP 分别为 [14,17,10] 和 [14,17,12]，为两个像素写入 4 字节数据。独立预期为两层且层距 2 mm。用 `./python-env sliceplane.py /tmp/review_lit/p08-spacings --expected-mm 2 -o /tmp/review_lit/p08-single-row.json` 得到 0 组、2 次拒绝，两者理由均为 nonpositive pixel spacing。标准准许单行或单列对应的间距为零。建议按对应维度判断，保留多行/多列的零间距和所有负值的拒绝逻辑，增加行/列互换与普通二维数据复验。[DICOM PS3.3 §10.7.1.3](https://dicom.nema.org/medical/dicom/current/output/chtml/part03/sect_10.7.html#sect_10.7.1.3)

## V2 独立复验

受审提交 `ee9ff0c8e81f0dabf5a79a82fedacbea5de7cb3a`，工作区受审文件与提交一致。再次执行原失败命令并覆盖原报告，退出 0，有序两层、间距 2 mm、拒绝数 0。用另建的单列 2×1 及单像素 1×1 各两张，分别给予 [0.7,0] 与 [0,0]，同样得到 2 mm、零拒绝。1×2 图的列间距 0、2×1 图的行间距 0、1×2 图的行间距 −1 均逐文件拒绝。正常 2×2、间距 [0.7,0.7]，以及重新运行的随附规则栈均被正确接纳。**A08 关闭，该版本在声明的经典单帧 CT/MR 空间元数据审计范围内通过。**

## V3 空间变换审查

冻结提交 `21a75b190c1df5c0c33e9c8fac552e7168f794e6`。自行写入五张 3×4 CT Part 10，IOP=[0,1,0,0,0,1]、PixelSpacing=[1.8,0.7]、IPP=[32+2k,−5+0.3k,18]。以 `./python-env sliceplane.py <目录> --expected-mm 2 -o <JSON>` 导出矩阵，逐文件用 SimpleITK/GDCM 读取，针对五层共 60 个像素调用 TransformIndexToPhysicalPoint；所有位置均在 1e−10 mm 内匹配。例如 [列3,行2,层1] 返回 [34,−2.6,21.6] mm。导出矩阵采用的行列方向与各自的像素间距正确。

**中等问题 A08-2，V3 待复验，负责人 P08。** 把第二个 IPP 坐标改为 −5+[0,0.008,0.016,0.008,0]，默认容差 0.01 mm，各步独立面内位移均是 0.008 mm。首末点连线到中层的残差为 0.016 mm。程序正确收回变换，记录最大角点误差 0.016000000000000014 mm 与文件 2.dcm，但整组仍标记 regular 且 CLI 退出 0。按 README，“所有输入组通过几何判据”才返回 0，自动导入不能只依赖此退出码。建议将实际检出的角点误差超限加入 stack issues 并复核分级。

## V4 独立复验

受审提交 `4b9a50e0b6307770afeda13e1ca80fe6391f0e65`，源码与该提交一致。在此前未修改的五个轻微弯曲层面上再次运行相同入口；CLI 现退出 1，整组 review，标明 affine_corner_mismatch，保留中层文件 2.dcm 与误差 0.016000000000000014 mm，抑制了失真的矩阵。另重跑恒定面内偏移的五个层面，仍可导出零残差的斜切矩阵，并保留原有逐层横移提示。单行 [0,0.7] 夹具和随附 regular 均为 regular、有矩阵、残差 0；shifted 重位例仍要求复核且无矩阵。**A08、A08-2 均关闭，V4 在承诺的空间元数据审计范围内通过。**
