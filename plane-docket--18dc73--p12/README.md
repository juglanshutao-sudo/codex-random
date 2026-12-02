# 显微图层映射簿 · Plane Docket

打开一份 OME-TIFF，在拆分多通道堆栈前核对每个逻辑图层落在哪个文件、哪个主 IFD。管理员可以按 Z、时间 T、通道 C 查询，也可以从文件页反查全部声明。使用 Python 3.10+ 标准库，运行时无需联网。

```sh
python plane_docket.py examples/official/tubhiswt_C0.ome.tif
python plane_docket.py examples/official/tubhiswt_C0.ome.tif --image Image:0 --plane 0 0 1
python plane_docket.py examples/official/tubhiswt_C0.ome.tif --page tubhiswt_C1.ome.tif 0
python plane_docket.py examples/reverse.ome.tif > reverse.csv
```

真实例子出自 OME 官方 Tubhiswt 2D 数据。第一条命令导出两个通道，均指向 IFD 0；第二、三条应返回同一条 C1 记录。每条包含 OME Image ID、零基 Z/T/C、状态、相对文件名、零基主 IFD 序号、根 UUID 和 TiffData 的一基顺序号。CSV 只写到标准输出。全数据诊断写入标准错误，即使查询只选中其中一层。保存 CSV 时请选择新文件名。

[真实样本的完整结果](evidence/official.csv) · [来源及许可](examples/SOURCES.md) · [需求与参照](docs/design.md)

## 映射和异常

对每个 Image，按 DimensionOrder 中 XY 之后从快到慢的三轴，把 FirstZ/T/C 换算为混合进位的起点，再展开 PlaneCount。缺省的三个起点、IFD 均为零。带 IFD 属性时缺省长度为一。省略 IFD 和 PlaneCount 时采用目标 TIFF 的主 IFD 数，并忽略超出逻辑尺寸的多余主 IFD。显式越过逻辑尺寸时，保留范围内的声明并输出诊断。没有分配的物理页在规范中可以合法存在。

| 状态 | 含义及定位方式 |
|---|---|
| mapped | 声明唯一，文件、页号、宽高及每像素样本数通过检查 |
| missing | 该坐标缺少可定位的声明，结合标准错误查看缺文件等原因 |
| coordinate_conflict | 多条声明争用同一逻辑坐标，CSV 展示各自来源 |
| page_conflict | 一个文件页出现在多个声明中，反查该页可见所有竞争者 |
| absent_ifd | 声明页号超过主 IFD 链 |
| multisample_ifd / size_mismatch | 实际 TIFF 页的样本数或宽高与支持的单样本布局不符 |

一个声明可有多个状态，用加号连接。退出码 0 表示检查通过且查询命中，1 表示映射异常、不可解析的分项或无匹配，2 表示主文件无法建索引、遇到全局上限或参数错误。

支持 OME 2016-06、多 Image、经典 TIFF 和 BigTIFF 的两种端序、每通道单样本。带 FileName 的 UUID 引用在入口文件目录及其子目录定位，并核对目标文件根 UUID。无 FileName 时按 UUID 扫描同目录 .tif/.tiff，重名身份报错。入口文件提供全套映射声明，关联文件提供自己的 UUID 与物理页。BinaryOnly companion、其他 OME 命名空间、RGB 多样本通道、SubIFD 子分辨率和各成员 XML 元数据一致性比较均超出当前实现。报告检查地址，不能证明像素块完整或采集参数正确。每批最多 500,000 个逻辑坐标及映射声明，每文件 500,000 个主 IFD，首段 XML 上限 32 MiB。

## 复验

```sh
python -m unittest discover -s tests -v
python examples/make_cases.py
python plane_docket.py examples/conflict.ome.tif
```

最后一条预期退出 1，显示 Z0 的两条竞争声明和缺失的 Z1。每个生成样本的像素值为物理 IFD 序号，便于在普通 TIFF 阅读器中复查。V0 的独立探查可选用 Pillow 运行 `python evidence/v0_probe.py`。[阶段记录](docs/iterations.md) · [冲突实例](evidence/conflict.csv) · [测试记录](evidence/v1-tests.txt)

## 真实时间序列与 Z 栈

OME 官方 Tubhiswt 3D 有 2 个通道、20 个时间点、每个通道一个文件；IFD 序号沿时间递增。Tubhiswt 4D 将 2 个通道和 43 个时间点拆成 86 个文件，每个文件的 10 个 IFD 对应 10 个 Z 层。跨两个入口文件重复导出，并用 Pillow 独立遍历全部主 IFD，核对了 40 和 860 个地址。暂时取走 4D 末成员后，报告准确定位到 C1、T42 的全部 10 个缺位。

| 数据集 | 文件数 | 检查层数 | 完整结果 |
|---|---:|---:|---|
| Tubhiswt 3D | 2 | 40 | [逐层 CSV](evidence/tubhiswt-3D.csv) · [验证记录](evidence/tubhiswt-3D.txt) |
| Tubhiswt 4D | 86 | 860 | [逐层 CSV](evidence/tubhiswt-4D.csv) · [验证记录](evidence/tubhiswt-4D.txt) |

原始压缩包约 4.6 MB 与 108.5 MB，可从[样本来源](examples/SOURCES.md)下载。本项验证额外使用 Pillow，实测版本 13.0.0。命令先验证原包 SHA-256，在临时目录解包后交叉检查坐标、目标页宽高、样本数、根 UUID 和查询往返。可用 `--csv 新文件.csv` 保存结果。

```sh
python -m pip install Pillow
curl -fLO https://downloads.openmicroscopy.org/images/OME-TIFF/2016-06/tubhiswt-3D.zip
curl -fLO https://downloads.openmicroscopy.org/images/OME-TIFF/2016-06/tubhiswt-4D.zip
python tools/verify_series.py 3D tubhiswt-3D.zip
python tools/verify_series.py 4D tubhiswt-4D.zip
```

## 交付与复验

[初评](docs/review.md) · [修正后的独立复验](docs/retest.md)
