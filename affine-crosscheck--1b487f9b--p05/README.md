# 双坐标体素尺

归档一份转换后的 NIfTI-1 时，同一体素中心可能带有两套物理坐标。把文件交给本工具即可并排复核 qform 与 sform、追到最大数值差的具体体素，并把完整矩阵和原始几何字段交给转换维护者。它只读头部，适合离线终端或流水线。适用对象为研究数据管理员。

## 第一份交接记录

Python 3.9+。运行工具和随附回归仅需标准库。在本目录执行：

```sh
python3 crosscheck.py samples/shift-3-4.nii --voxel 2 2 1
python3 crosscheck.py samples/example4d-geometry.nii.gz --json
python3 -B -m unittest discover -s tests -v
```

第一个文件的 qform 与 sform 都声明扫描仪空间。指定的体素 (2,2,1) 分别落在 (4,6,4) mm 和 (7,10,4) mm。八角点的数值差均为 5 mm。第二个样本保留一份公开四维文件的几何字段，差约 0.0000055014 mm。舍入产生的微小差别和空间语义需结合上游转换记录解释。[完整文本演示](evidence/V1-demo.txt) · [公开样本结果](evidence/V1-real-geometry.json)

## 如何读报告

- 单文件头先验 sizeof_hdr 和 n+1 标识。3～7 维都读维度，只取前三维作空间轴。按照 magic 自动辨别 gzip。仅解出固定头，不验证像素、扩展、压缩尾部完整性或医学方位。
- qform 从 (b,c,d)、非负实部 a、pixdim[1..3]、qfac 与平移重建。qfac 为零依规范作 +1。近半转采用约 3 个 float32 epsilon 的舍入容差，与本项目 NiBabel 参照口径一致。sform 直接采用三行 srow，允许剪切。基向量是矩阵列，行列式符号表示体素索引基映到坐标空间后的手性。归一化基三重积小于 1e−12 的变换记为退化。
- code=0 表示未声明。1～5 分别对应扫描仪、对齐、Talairach、MNI 152、其他模板；其他取值另列。两套都是有效已识别声明时才报告手性差异。只有 m、mm、µm 可以换算距离。坐标表始终使用头部空间单位，最后一列统一为 mm。空间 code 不同的差距仅是跨标签数值，代码相同也不足以确认同一个物理参考系。
- 八个角点是每轴 0 或 n−1 的体素**中心**。差向量为仿射函数，差长为凸函数，长方体内任一点对应的差长都不超过顶点最大值。相同最大值依 i、j、k 的枚举顺序选首个。单体素维度会重复同一点。可以用 `--voxel I J K` 检查盒内一点。
- JSON 中 `fields` 保留核查用字段，矩阵齐次末行为 (0,0,0,1)。`state` 为 active、unknown、unsupported 或 invalid。单侧声明有问题时仍保留另一侧的坐标，`maximum` 为 null。可解析的元数据报告退出 0；无法读取支持的头或坐标越界退出 2。

## 数据、验证与复现

[samples/example4d-geometry.json](samples/example4d-geometry.json) 仅记录 NiBabel 5.3.2 发布包中真实 example4d.nii.gz 的维度、单位、尺度和两套变换数值。原始文件 SHA-256 在 V0 记录内。本项目提供的同名几何夹具使用原创的全零 uint8 像素和新头，不含上游图像、描述字段或个人资料。大端微米、手算平移样本也由项目脚本生成。

```sh
python3 scripts/make_samples.py
python3 -B -m unittest discover -s tests -v
# 可选的独立参照复查，在装有 nibabel==5.3.2 和 numpy 的环境中执行
python3 scripts/v0_probe.py
python3 scripts/check_oracle.py
# 装有 FSL 时可复看相同几何样本
fslhd samples/example4d-geometry.nii.gz
```

V0 的证伪条件与试算先于通用读取器。V1 在独立 NiBabel 原始文件上逐元素、逐角点比对，最大坐标分量差为 2.85×10⁻¹⁴ mm 以内。FSL avwutils 2209.2 的 fslhd 在同一原始文件上读取两组矩阵，结果以六位小数打印；离线回归逐元素对照其存档。测试也覆盖错误 magic、坏压缩头、端序、未知单位、单侧缺失、手性和任意选点。详见 [证伪标准](stages/V0-plan.md)、[阶段记录](stages/V1.md)、[NiBabel](evidence/V1-nibabel.txt) 和 [FSL](evidence/V1-fslhd.txt)。

## 工作流参照与范围

| 参照 | 参照的能力及本工具覆盖范围 |
|---|---|
| [NiBabel](https://nipy.org/nibabel/nifti_images.html) | 支持多类文件和读写，可以分别读取两种声明，也提供选择最佳 affine 的途径。本工具面向两套坐标的交接说明，只实现 NIfTI-1 单文件的头部空间子集。 |
| [FSL](https://fsl.fmrib.ox.ac.uk/fsl/docs/utilities/fslutils.html) | fslhd 展示整套头字段、矩阵和方向，fslorient 也能参与方向维护。本工具按体素中心计算两侧物理位置，并保留原始声明以供复核。无修改方向、图像显示或重采样功能。 |
| [AFNI](https://afni.nimh.nih.gov/pub/dist/doc/htmldoc/nifti/qsform_code.html) | AFNI 结合模板命名、空间选择和环境设置解释数据所在空间。本工具独立列出代码与差距，具体模板版本、参考架和运动均须查上游文件或仓库记录。 |

核心难点在于四元数接近半转时的单精度舍入，以及区分数值几何与影像的真实物理参考系。临床诊断、头外边缘、左右解剖结论和配准准确性均超出当前交付。没有采集人工流程耗时或用户访谈数据。

## 追到具体变换项

运行 `python3 crosscheck.py samples/shear-and-shift.nii --voxel 3 2 1`。指定点的 s−q 位移为 (0,1,2) mm。原点贡献 (−1,0,2)，j 轴贡献 (1,2,0)，k 轴贡献 (0,−1,0)。两条轴与平移可以互相抵消。最大角点和指定点的分解同时进入文本与 JSON，分量沿头部坐标轴，使用原始空间单位；距离列仍统一为毫米。[实际输出](evidence/V3-demo.txt) · [回归](evidence/V3-tests.txt) · [NiBabel 交叉核验](evidence/V3-nibabel.txt)

V2 修正了近半转四元数的判界。[评审反例](reviews/peer-v1.md) · [修正与验证](stages/V2.md)。V3 增加有符号的四项分解和剪切样本；九项回归同时核对平移、缩放、剪切的分量和、所选点、最大见证点和微米单位。拆解用于回查写头步骤，跨空间的实际配准仍需外部参考。

V4 在两套坐标共享巨大原点时，直接用矩阵差计算每个角点的位移和距离。独立输入中两列绝对坐标显示相同，仍能找回正确角点的 1 mm 位移。[原缺陷与复验](reviews/final-v4.md)
