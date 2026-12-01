# 数据与工作流依据

2026-12-01 UTC 实际阅读 STScI 的 Kepler 光变曲线教程，其中 “The Aperture Extension” 打开第 2 号扩展，打印并绘制整数光圈图；第 1 号扩展保存光变曲线表。受众是检查观测档案、需要定位参与光度测量的像素的人。教程展示了现有 notebook 操作。我们推测一行 CLI 导出带坐标的窗口可减少装环境、调轴顺序和另写 CSV 的步骤。本项目实测了可离线导出和实际读取的字节数，未开展访谈或计时用户研究。[STScI 教程](https://spacetelescope.github.io/notebooks/notebooks/MAST/Kepler/Kepler_Lightcurve/kepler_lightcurve.html)

| 实际查看的参照 | 实现对照及差距 |
| --- | --- |
| Astropy FITS Image Data 的 Scaled Data 与 Data Sections 两节 | 保留原始、物理值并做分块读取。Astropy 还支持多维切片、完整 FITS 对象和读写。[文档](https://docs.astropy.org/en/stable/io/fits/usage/image.html) |
| NASA HEASARC CFITSIO 的扩展选择文档，并在本机调用 4.6.2 库的 HDU 导航与图像读取 | 使用唯一扩展名或数字定位，逐像素对照其读取结果。CFITSIO 可按表达式筛表、计算列，本项目聚焦二维数值导出。[CFITSIO](https://heasarc.gsfc.nasa.gov/docs/software/fitsio/filters.html) |
| STScI Kepler 教程的 Reading FITS Extensions 和 The Aperture Extension，两节中实际检查整数矩阵与测光位标记解读 | 支持从多扩展文件取光圈窗口并按坐标导出。教程同时绘制光变曲线，本工具没有拟合或绘图步骤。[教程](https://spacetelescope.github.io/notebooks/notebooks/MAST/Kepler/Kepler_Lightcurve/kepler_lightcurve.html) |
| IAU FITS Standard 4.0，§4.4.2.5、§5 | BSCALE、BZERO 的物理量方程、存储域 BLANK、伪无符号整数及 IEEE 类型是格式依据。只校验提取像素所需结构；完整的标准符合性校验未实现。[FITS 标准](https://fits.gsfc.nasa.gov/standard40/fits_standard40aa.pdf) |

## 样本来源及再分发

Kepler 任务观测的 KIC 8644288（Kepler-18），Q0，DR25，长曝光光变曲线产品。从本仓库既有 kepler-18-observatory 的 MAST 归档副本逐字节复制一个文件，核对其来源清单和散列。该样本保留原始 FITS 头、表和光圈，未修改；现有项目的实现未被复用。77,760 字节，SHA-256 为 `03e3c41e5722bc95def2a2b905adebbfde8273dd19ba4ebdd0b73fced84e286c`。[原始 MAST S3 对象](https://s3.amazonaws.com/stpubdata/kepler/public/lightcurves/0086/008644288/kplr008644288-2009131105131_llc.fits)

AWS 开放数据登记的 Kepler 元数据将该数据集列作公有领域，并要求在同行评审论文中致谢。数据由 NASA Kepler 任务采集，存档于 STScI 的 MAST。美国 Kepler 研究机构由 NASA Science Mission Directorate 资助。STScI 由 AURA 依 NASA 合同 NAS5–26555 运营。[登记与使用条款](https://raw.githubusercontent.com/awslabs/open-data-registry/main/datasets/mast-kepler.yaml) · [MAST 致谢说明](https://archive.stsci.edu/publishing/mission-acknowledgements)

calibration.fits 是自制的合成示例，数值及标记由 tests/fixture.py 完整给出。源代码、测试与文档在本项目独立编写。应用执行时仅使用 Python 标准库。CFITSIO 是可选系统库，测试通过 ctypes 调用，没有随项目打包。网页阅读工具用于核对资料，shell、Python unittest 和 CFITSIO 用于实测。 
