# 参照、材料与适用条件

## 三个工作参照

下列三页于 2026-12-02 打开并查阅；列出的需求推断是本项目的实现选择。

| 参照 | 查阅的位置与原意 | 项目落实与差距 |
| --- | --- | --- |
| [Matthew Craig，CCD Data Reduction Guide，§1.4](https://www.astropy.org/ccd-reduction-and-photometry-guide/v/dev/notebooks/01-05-Calibration-overview.html) | “Calibration overview”给出原片为偏置、暗电流、噪声和灵敏度调制天空及星光的和；§1.4.2.4 按两种曝光的比例缩放先去偏置的暗场。 | 将偏置、暗电流率、相对灵敏度各写一张 FITS。用双扣偏置基线和确定性点源检验运算顺序。指南还讨论随机噪声传播；此版偏重确定性校准和掩膜，没有误差阵列。 |
| [Siril 1.4.4，“Calibration”](https://siril.readthedocs.io/en/stable/preprocessing/calibration.html) | “Dark”展示 600 s 对 60 s 的缩放例子，说明温度与增益兼容的重要性；“Flat”要求均匀且未饱和的平场并说明主平场归一。 | 使用显式曝光，不估计暗场最优缩放系数。逐帧扣偏置、暗场并自己的中位数定标；输出保留比例因子，无效点保留缺测状态。Siril 的完整堆叠、星像对齐及坏点插值超出这里的范围。 |
| [ccdproc 2.5.1，ccd_process API](https://docs.astropy.org/projects/ccdproc/en/stable/api/ccdproc.ccd_process.html) | 参数表列有配对的 dark_exposure、data_exposure、曝光时间单位、dark_scale、bad_pixel_mask（1 坏 0 好），并将 bias、dark、flat 列为依序处理的步骤。 | 清单统一秒、原图 ADU，输入全程可携带静态掩膜，输出可解释的逐位原因和实际扣除量；本项目从原片构建主帧。用户可利用标准工具继续 overscan、裁切、增益转换和测光。 |

观察者要能回答“哪一步使这个像素的计数改变了”。因此把主帧、曝光尺度和复算像素一并交付，并以独立解码误差和星孔径和作为验收指标。这是依据文档工作流程提出的需求，未做用户访谈。

## 真实材料

Erik Tollerud（观测者）与 Matthew Craig 于 2019-06-24 发布 *Sample raw images from cryogenically cooled Large Field Camera chip 0 at Palomar Observatory*，Zenodo 记录 3254683，CC BY 4.0。本文中的真实输入及其校准产物、实拍图版为该材料的裁剪和处理衍生物，延用 CC BY 4.0。归属及修改说明随分发保留。[永久记录](https://doi.org/10.5281/zenodo.3254683) · [许可](https://creativecommons.org/licenses/by/4.0/) · [原始包](https://zenodo.org/api/records/3254683/files/example-cryo-LFC.tar.bz2/content)

原包 `example-cryo-LFC.tar.bz2` 为 161,627,346 字节。发布者 MD5 与下载实测均为 `6ea21afd854eac1da770daa1a548cf6e`。来自 LFC 0 号芯片上十张 2080 × 4128 的原片。全部取以零起算的 x=[552,616)、y=[1758,1822)，保留实际 64 × 64 ADU。原片第 2049 列起有 overscan（FITS 一起算）；本切块完全位于有效区域。裁剪时重新写入有符号 16 位加 BZERO=32768，保留选定观测头和裁剪原点。部分原片的 FILTER 卡含多余分隔符；新头保留可解析的 g、i 或 r。本项目未做天体位置重标定。[每个源文件的 SHA-256](examples/palomar/sources.json)

科学帧 037 和三个 g 平场来自 2016-01-16，三个偏置来自 2016-01-15，三个 300 s 闭快门暗场来自 2016-03-13。档案内 darks 文件夹与教学指南提供跨夜暗场，使用相同芯片与增益。帧头未提供可核对的 CCD 温度；跨夜偏置漂移及暗噪声使这组数据适合演示，不能据此证明科学流量准确度。科学原片切块峰值 58,196 ADU。本演示设置 50,000 ADU 的保守可用上限，避开星核平台，实际仪器的线性上限须由观测者给定。裁剪限制了平场归一范围，因此演示光度尺度为该切块的中位响应。[指南实拍工作流 §5.1](https://www.astropy.org/ccd-reduction-and-photometry-guide/v/dev/notebooks/06-03-science-images-calibration-examples.html)

从解包后的原始目录复建完全相同的切块与输入清单：

```sh
python tools/crop_palomar.py /path/to/example-cryo-LFC new-palomar
```

## 原创材料

合成偏置、暗场、平场、科学图、真值及坏像素图都由 [正向模型](tools/synthetic.py) 生成，与实拍资料分库存放。程序和文本为本项目编写；第三方文档只作技术参照。

## V3 留出观测

留出样本来自同一份 CC BY 4.0 的 Zenodo 包、同一芯片和同一坐标裁剪。三月暗场中 ccd.023.0.fits 为 7 s，ccd.017.0.fits 为 70 s；它们与三个参与拟合的 300 s 暗场编号互异。各文件来源映射、SHA-256 及裁剪改动说明与原来十张样本同样可追溯。运行 `python tools/crop_palomar.py /path/to/example-cryo-LFC new-palomar --holdouts new-checks` 将重建两组目录及可运行清单。[留出帧来源摘要](examples/dark-checks/sources.json) · [Tollerud 与 Craig 的数据记录](https://doi.org/10.5281/zenodo.3254683) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
