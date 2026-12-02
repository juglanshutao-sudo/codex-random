# 层面序册 · Sliceplane

研究数据导入前，先看每张单帧 CT/MR 切片在空间里的位置。把一组 DICOM 文件交给命令行，会得到有序的平面、各层来源、层距和面内位移；需要人工判断的文件保留在报告中。批次 20261202-52f415bb，项目 P08，负责人 /root/p08。

## 运行示例

要求 Python 3.10+ 和 pydicom 3.x。已有 3D Slicer 5.12 的机器可直接使用其 PythonSlicer。启动器先检查当前 Python、再找 PythonSlicer；也可设置环境变量 `SLICEPLANE_PYTHON`。在常规 Python 环境执行 `python -m pip install -r requirements.txt` 后即可直接运行 `python sliceplane.py`。核心工具只读标准几何字段，无需联网和解码像素。

进入本项目目录，运行以下两例。Windows 可将 `./python-env` 换成已装依赖的 `python`。

```sh
./python-env sliceplane.py examples/regular --expected-mm 2 -o regular-report.json
./python-env sliceplane.py examples/shifted --expected-mm 2 -o shifted-report.json
./python-env -m json.tool shifted-report.json
```

第一例把混合显式/隐式 VR 编码的三张矢状切片排成 `z.dcm → a.dcm → m.dcm`。文件名字母顺序和实例号升序均排错。几何中心沿法向处于 0、2、4 mm，全程层距为 2 mm。第二例的退出码为 1，报告已成功写入。在 `stacks[0].planes[1].members` 可找到 b.dcm、c.dcm 两个同位来源。打开 `intervals[1]`，该步长是 4 mm，面内位移是 0.5 mm，`max_shift_pair` 指向给出该位移的两份文件。两张同位文件有不同实例与不同合成像素值。[规则栈结果](evidence/regular.json) [需复核的结果](evidence/shifted.json)

接收真实文件时，位置参数可混合文件与目录。目录递归读取，接受无扩展名，但夹在其中的非 DICOM 文件也会列入 `rejected`。复核来源后，可仅传应保留的文件重新生成报告。输出目录需已存在，上次保存的同格式报告可以原子替换；已有的其他文件会触发退出码 2。指定目录内的当前输出文件会被略过，显式指定同一路径作输入和输出会被拒绝。源图像不会被改写。

| 参数或状态 | 意义 |
| --- | --- |
| `--expected-mm 2` | 使用给定的中心间距作参考。不指定时，以观测到的相邻组中心间距的中位数作比较，只有两个平面时没有条件凭相互比较判断非均匀采样。 |
| `--mm 0.01` | 默认毫米绝对容差，用于同层分组、层距、像素间距及面内位移。 |
| `--angle-deg 0.1` | 行轴与列轴分别相对同一参考图的夹角容差。方向余弦自身的正交、单位长度检查使用 0.001。 |
| 退出码 0 / 1 / 2 | 所有输入组通过几何判据 / 报告已保存且有复核项或单层证据不足 / 参数或文件操作失败。 |

## 判据及读报告的方法

按 StudyInstanceUID、SeriesInstanceUID、FrameOfReferenceUID 联合分组。各组以 SOP 实例 UID、文件路径确定稳定参考系。设参考图行列单位方向为 r、c，令 n = (r × c) / ‖r × c‖。每个首像素中心 p 的坐标为 p·n。面内轴翻转即使保留相同法向，也会被标为 `mixed_orientation`。混合方向组可从 `files` 逐文件核对轴向偏差及原点，无法给出整组的公共层距。

同位候选按投影位置排序。相邻差小于等于容差的各成员归为一组，公开最小至最大跨度。如果甲近乙、乙近丙而甲丙已超容差，报告 `tolerance_chain`。每个层间步长保留所有可能端点的最小、最大法向跨距。对其中的源文件对，平面内位移为 Δp − (Δp·n)n，保存最小、最大位移及最大者的文件见证。一次组对的组合超过 10,000 时，保留来源及法向区间，横移返回 null 和 `shift_pair_budget`。维度和像素间距不一致、实例标识重复、读头警告均单列。两次独立序列各自规则时，可以同时得到两组规则栈。

该报告审计经典 CT/MR 单帧 Part 10 文件中的空间元数据，支持显式/隐式 VR 小端。增强多帧、压缩等其他传输语法或影像类型会逐文件指出。图像几何需要首像素位置、行列方向、尺寸、像素间距和空间参考标识，读头工具不检查像素完整性、同位文件的图像内容或扫描仪身份。坐标绝对值限 10¹² mm。单层无法测层距，面内平移的一个可能来源是倾斜采集；规则栈筛选把它呈交复核。采样间断的原因和同位多次采集的用途需要采集协议或清单才能确定。报告含源路径与 DICOM UID，分享前可核查其中的研究标识。

## 实际需求与参照差距

ITK 支持讨论中的使用者核对了六对位置相同、SOP UID 不同的图像。3D Slicer 工单用相同数据的两种命名复现了加载入口产生 0.49507 mm 和预期 0.8 mm 层距的差异。本工具可把触发问题的文件、空间坐标和间距直接交给数据交付者。需求来自这两次有具体复现的工作流，当前没有针对本站点的数据覆盖率估计。[ITK 同位切片案例](https://discourse.itk.org/t/how-to-handle-duplicte-dicom-slices-using-simpleitk/3224) [Slicer #7730](https://github.com/Slicer/Slicer/issues/7730)

| 查阅或运行的参照 | 对照结论和边界 |
| --- | --- |
| DICOM PS3.3 C.7.6.2 与 PS3.10 §7 | 对照了患者空间的首像素中心、行列余弦、层厚及文件语法。采用 pydicom 读取头部。支持范围列在上节，这是一组几何检查。[图像平面](https://dicom.nema.org/medical/dicom/2023a/output/chtml/part03/sect_C.7.6.2.html) [文件格式](https://dicom.nema.org/medical/dicom/current/output/chtml/part10/chapter_7.html) |
| SimpleITK ImageSeriesReader 与 GDCM | 已运行其排序器及 GDCMImageIO。规则矢状组次序一致。重复层位例中，本机版本的排序结果按深度为 6、2、2、0，本工具保留按公共法向的三个层位和中间两份文件。该结论限于随附夹具；SimpleITK 另提供体数据读取与重采样。[示例文档](https://simpleitk.readthedocs.io/en/latest/link_DicomSeriesReader_docs.html) |
| Slicer DICOMUtils.getSortedImageFiles | 已查阅逐文件轴投影源码。本工具另检查各图行列轴并导出相邻平面位移。Slicer 的交互查看和采集几何正则化有助于后续肉眼复核，当前成品负责导入前的离线交付记录。[源码](https://github.com/Slicer/Slicer/blob/main/Modules/Scripted/DICOMLib/DICOMUtils.py) |
| pydicom dcmread | 实际运行 specific_tags 和 stop_before_pixels，另以 SimpleITK 的 GDCM 独立读取外部样本，逐项比对几何字段。[读取 API](https://pydicom.github.io/pydicom/stable/reference/generated/pydicom.filereader.dcmread.html) |

## V0 与 V1 复现

- **V0** 用矢状切片和两份同位文件验证投影次序与独立 GDCM 排序的关系。所有患者 z 都相同，按名称或仅按 z 排序会混淆层位。原始记录保存了文件名、实例号、位置和 GDCM 返回的原始顺序。[V0 原始输出](evidence/v0.json)
- **V1** 增加真实 Part 10 读头、空间参考分组、角度检查、候选平面合并、位移见证、异常后继续、命令行与可重开 JSON。运行 11 个流程测试，包括刚体变换、容差链条、面内双轴反向、重复 UID、错误恢复及输出保护。浮点量按物理容差比较。[测试记录](evidence/tests.txt)
- **外部样本** 使用 pydicom 附带的 CT_small、MR_small、MR_small_implicit，分别经独立子进程写报告、重开 JSON，和 SimpleITK 2.5.5 的 GDCMImageIO 对比首像素中心与行列方向。三份全部相符，两份 MR 为同一图像的不同编码。证据保留输入 SHA-256 及数值。每次只提供一张，结果为层距证据不足。外部样本由 pydicom 提供，其来源说明将原 CT/MR 图像追溯至 DICOM WG-04。[样本复核记录](evidence/external.json) [来源说明](https://github.com/pydicom/pydicom/blob/main/src/pydicom/data/test_files/README.txt)

```sh
./python-env -m unittest -v test_sliceplane
./python-env phantom.py examples
./python-env probe.py
./python-env verify_specimens.py
```

前两条只需 pydicom。最后两条额外使用 SimpleITK，实测 pydicom 3.0.2、SimpleITK 2.5.5。重复运行生成器会重建两个示例子目录中的同名夹具。独立试验记录使用开发与验收技能中的先设断言、反例及实际执行复核。源码、构造器、合成图像与报告按本目录 MIT 许可证提供。外部测试影像未随项目复制，pydicom 和 SimpleITK 分别服从其上游许可证。项目的独立审查状态由批次负责人记录。

### 从层序到空间坐标

V2 根据 DICOM PS3.3 §10.7.1.3 修正单行、单列图像的零像素间距检查。各自对应的维度须为一，负间距仍拒绝。[单维度回归](evidence/v2-tests.txt)

V3 在至少两张、无同位歧义且尺寸一致的层上估算列、行、层索引到患者毫米坐标的 4×4 矩阵。首末层给出每层位移向量，可表示恒定的层间横移。程序在每一层的四个角与实际标签比较，误差超出容差时报告最差角点并收回矩阵。这个检验证明所报告的线性坐标近似满足给定几何容差；采集完整性和临床判读另需证据。[导出例](evidence/v3-regular.json) · [恒定横移和非线性偏移测试](evidence/v3-tests.txt)

[独立验收与修正复验](reviews/acceptance.md)
