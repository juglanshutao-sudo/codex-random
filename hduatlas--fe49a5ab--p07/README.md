# HDU Atlas · 查询 FITS 图像像素

Kepler 的光变曲线文件把光度表和光圈图放在两个不同的扩展。要查某个像素是否进入测光光圈，可以先列出文件目录，再直接导出光圈图的一块窗口。HDU Atlas 输出原始值、经缩放的物理值、缺失状态和图像坐标，方便归档人员将结果交给表格或下游脚本。

## 用真实观测查一次光圈

在本目录运行，环境为 Python 3.10+，应用仅用标准库。随附 Kepler-18 第 0 季公开 FITS 文件，可离线复现。

```sh
sample=samples/kplr008644288-2009131105131_llc.fits
python hduatlas.py inspect "$sample"
python hduatlas.py pixel "$sample" APERTURE 5 4
python hduatlas.py cutout "$sample" APERTURE 4 3 7 5 > aperture.csv
```

目录中第 1 号 HDU 是 476 行的 LIGHTCURVE 二进制表，第 2 号是 10×7 的 APERTURE 图像。光圈图坐标 (5,4) 的值为 3，按位与 2 的结果为 2，表示它进入最佳测光光圈。在导出的 12 个像素中，x=5 至 7、y=4 至 5 共有六个像素具有此标记。[实际 CSV](evidence/aperture.csv) · [运行记录](evidence/demo.txt)

HDU 编号从 0 开始。图像轴按 FITS 的 x、y 排列，坐标从 1 开始，矩形两端都包含。输出从最小 y 开始，每行沿 x 递增。若名称重复，请选编号。检查目录的机器可读格式可用 `inspect "$sample" --json`。[样本目录 JSON](evidence/kepler-hdus.json)

## 交付可重开的 FITS 子图

```sh
python hduatlas.py cutout "$sample" APERTURE 4 3 7 5 --fits aperture-stamp.fits
python hduatlas.py inspect aperture-stamp.fits
python hduatlas.py pixel aperture-stamp.fits 0 2 2
```

输出是单主图像 FITS，可以交给其他读取器。子图 (2,2) 对应输入图像 (5,4)，像素值仍为 3。其线性 WCS 表示**当前输入图像的一基像素坐标**，保留轴向和像素间距。需要赤经、赤纬或 CCD 探测器行列时，通过源文件名、HDU 编号和原图坐标回到源文件。文件名字段使用百分号编码以容纳非 ASCII 名称。

程序直接复制选中像素的存储字节、BSCALE、BZERO、BLANK、BUNIT，并复制所选头中的观测对象、仪器等识别字段。浮点 NaN 的位模式同样保留。使用新的输出路径；已有文件会得到明确提示。保存的 4×3 子图可用 CFITSIO 独立重读。[下载示例 FITS](evidence/aperture-stamp.fits) · [CFITSIO 复验输出](evidence/v3-stamp.txt)

## 核对数值与缺失标记

```sh
python hduatlas.py cutout samples/calibration.fits 0 1 1 3 2
```

第二个样本是人工构造的 3×2 校准图。存储值 257 对应 74.25 adu/s；存储值 −32768 命中 BLANK，物理值一栏为空。浮点图像里的 IEEE NaN 也导出为空，状态列分别记录 `blank` 和 `nan`。无 BUNIT 时单位栏留空。光圈样本本身保存的是位掩码，数值不表示光度。[校准图输出](evidence/calibration.csv)

## 可读范围与复验

普通本地 FITS 文件支持六种标准 BITPIX，目录可跳过 ASCII 和二进制表、表堆及随机组。像素读取支持二维的主图像和 IMAGE 扩展，使用图像本地的像素坐标。压缩图像扩展标记为 COMPRESSED_IMAGE。解压缩、读取表列、WCS 天球坐标变换属于其他工作流。截断的头部、缺少填充、表被选作图像、坐标越界等错误会给出诊断并返回失败退出码。

```sh
python -m unittest discover -s tests -v
sh evidence/replay.sh
python tests/oracle.py
python evidence/stamp-check.py
```

前两条命令可离线运行。后两条调用可选的原生 CFITSIO。本次在 Linux、CPython 3.12.14、CFITSIO 4.6.2 上逐一核对了真实文件的全部 70 个像素。缺少 CFITSIO 时单元测试会明确跳过交叉核对项。[设计与阶段记录](docs/design.md) · [数据来源、再分发与参照](docs/sources.md) · [13 项最终测试](evidence/v3-tests.txt)
