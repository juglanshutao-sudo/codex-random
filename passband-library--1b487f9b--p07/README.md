# 光谱过带台

在实验室测到的一列光谱上，目标传感器的一个波段往往跨过好几个测量通道。它覆盖到哪些源通道，有多少实测支撑？本工具将 ENVI 光谱库中的每条谱投到给定通带，可用中心和半高宽建模，也可输入仪器的相对响应曲线，输出重采样值、有效覆盖比例及可复算的逐通道贡献。用于遥感资料交换和参考谱准备。USGS 谱库同时提供实测与重采样产品，体现了这一工作场景。[USGS Spectral Library v7](https://www.usgs.gov/publications/usgs-spectral-library-version-7)

## 运行与读数

Python 3.10 或更新版本，运行时只用标准库。从项目目录执行：

```sh
python3 passband.py examples/teaching.hdr examples/targets.csv > result.json
python3 -m unittest discover -s tests -v
```

`examples/demo.json` 是上述命令的完整参考输出。`examples/teaching.hdr` 和 `.sli` 是原创两行合成谱。蓝绿窗口的中心是 495 nm、FWHM 为 20 nm，均分采样于 490 和 500 nm 的两通道。样本 A 的 0.210、0.360 各贡献一半，输出 0.285、`full`。样本 B 在 500 nm 缺测，输出 0.420、`partial`，几何覆盖为 1/2。坏带窗口有几何支撑而没有有效数据，返回 `no_valid_data`；750 nm 处没有任何交叠，返回 `no_overlap`。这两种情况下数值为 JSON `null`。源索引、谱行号均从 1 起算。

- `sources` 为有正长度交集的源通道，含交集端点、正态概率质量、归一权重、已缩放的源值、贡献或剔除原因。逐项贡献求和可复算非空值。
- `nominal` 覆盖所有相交源带，`valid` 只含这条谱的有效通道。`length_fraction` 是区间并集长度除以目标 FWHM；`response_fraction` 是相同并集的高斯积分除以整个目标半高宽区间的积分。相交源带在覆盖率中只计一次。
- 报告按输入顺序保留所有目标及所有谱行。空缺测、坏带与轻微的带边损失可能在不同谱行出现，做材料判读前宜逐行查看 `valid`。

## 用仪器响应曲线重采样

运行下列命令，样本 A 的蓝绿窗口输出 **0.317142857**。同一段 485–505 nm，原高斯模型给出 0.285。曲线在长波侧的峰值让 500 nm 的 0.360 占有效权重的 5/7。样本 B 在这一通道缺测，曲线加权覆盖只有 2/7，而几何长度覆盖为 1/2。[完整曲线演示](examples/curve-demo.json)

```sh
python3 passband.py examples/teaching.hdr --response-curves examples/asymmetric-response.csv
```

响应 CSV 的四列为 `name,wavelength,response,unit`。同名节点按行序连接，波长须严格递增，振幅须非负，曲线须含正面积。相邻节点之间线性插值，端点外响应为零，首末节点可非零。两个零节点之间的平台不参与有效支撑。程序对裁剪后的每一段作梯形积分，可以保留非对称线形、裙部及分离的响应峰。曲线模式的 `support_nm` 列出各段支撑，`length_fraction` 相对这些区间的总长度，`response_fraction` 相对整条曲线积分。单条贡献的 `response_mass` 是该区间在整条目标响应中的份额。若单个源带横跨两个被零平台隔开的峰，会有两条同源贡献，二者都计入最终值。

### Landsat 8 OLI 实测响应复算

用 ACOLITE 转录的 Landsat 8 OLI 平均响应表中两个响应非负的波段，与下面 NASA PDS 实测谱相配。高斯参照的中心为左右半峰交点的中点，宽度为两点间距。源谱同用 10 nm 情景带宽。两列数值之差同时包含高斯形状假设与半高宽外截断的影响。原始表还提供响应标准差，本次用平均响应。[ACOLITE 固定版本数据，表头注明 NASA 来源](https://raw.githubusercontent.com/acolite/acolite/a030bc464488d19fda8aa07161db923321fbe156/data/RSR/L8_OLI.txt)

| OLI 波段 | 响应节点 | 表列范围 nm | 曲线结果 | 配对高斯 | 曲线减高斯 |
|---|---:|---|---:|---:|---:|
| 1 沿海气溶胶 | 33 | 427–459 | 0.892566771 | 0.892478014 | +0.000088757 |
| 8 全色 | 205 | 488–692 | 0.900024939 | 0.899960943 | +0.000063996 |

先按下方步骤取得 `c01ag0.tab` 并生成 `relab-example/`，再执行：

```sh
curl -fL https://raw.githubusercontent.com/acolite/acolite/a030bc464488d19fda8aa07161db923321fbe156/data/RSR/L8_OLI.txt -o L8_OLI.txt
python3 examples/import_oli.py L8_OLI.txt > oli.csv
python3 passband.py relab-example/relab.hdr --source-bands relab-example/assumed-widths.csv --response-curves oli.csv > oli-result.json
python3 examples/import_oli.py L8_OLI.txt --gaussian > oli-fwhm.csv
python3 passband.py relab-example/relab.hdr oli-fwhm.csv --source-bands relab-example/assumed-widths.csv > gaussian-result.json
# 在包含 NumPy 和 SciPy 的可选环境内独立复算
python3 evidence/verify_rsr.py c01ag0.tab L8_OLI.txt
```

导入器核验 OLI 文件 SHA-256。其他波段带有少量负振幅，未纳入对比。SciPy 对原表读数和曲线逐段积分，两个输出与本工具分别相差 1.11e−16、2.22e−16。两份公开原表需在首次运行时下载，随后可离线复算。[验证数值](evidence/V3-real-sensitivity.txt) · [阶段与剩余边界](evidence/V3.md)

## 换自己的文件

输入 ENVI Spectral Library，`samples` 对应波长、`lines` 对应谱、`bands=1`；接受类型 4/5（float32/64）、大小端、非零 header offset、换行花括号列表。二进制默认与 `.hdr` 同名并使用 `.sli` 后缀，`.sli.hdr` 则去掉 `.hdr`。其他路径使用 `--binary`。源中心波长须严格递增、FWHM 为正。可提供 `--source-bands my-source.csv` 指定已有测量轴的带宽，中心须逐项吻合；该选项优先于头内 FWHM。没有带宽时程序要求提供明确依据。支持 nm、µm/μm/um 及常见英文全称。目标 CSV 可混用单位，`center` 与 `fwhm` 同行同单位。

```csv
name,center,fwhm,unit
绿光,550,30,nm
近红外,0.85,0.04,µm
```

数据在屏蔽 `bbl=0`、非有限值和 `data ignore value` 后除以 `reflectance scale factor`（默认 1）。名称包含逗号的 ENVI 列表、非浮点编码及波数轴暂未支持。工具读整份光谱库并产生详细 JSON，规模较大的交付应先选取所需谱行与通带。

## 高斯模型与验证边界

源值在其半高宽区间内视为常量，目标响应用高斯近似，标准差为 FWHM / √(8 ln 2)。在各交集上用误差函数积分，然后以所有有效交集的质量和归一。相互覆盖的两个源通道各保留一个观测贡献。这是与 Spectral Python 可比的模型假设；同一区域多次观测带来的权重和区间并集解释的是两个量。只在目标半高宽内积分。光谱形状超出测量范围、仪器真实响应与高斯的分歧会影响外推判断；此程序不做外推或材料鉴别。

| 比较对象 | 现成能力 | 本项目实测范围及差距 |
|---|---|---|
| [ENVI Spectral Resampling](https://www.nv5geospatialsoftware.com/docs/SpectralResampling.html) | 波长、FWHM、实际过滤函数等采样选项 | 支持显式 FWHM 和离散响应曲线，曲线由调用者提供。 |
| [Spectral Python BandResampler](https://www.spectralpython.net/class_func_ref.html#bandresampler) | 可构造复用的重采样矩阵，还可推断缺失带宽 | 本项目提供逐行缺测屏蔽与贡献证据和曲线模型；高斯通带不推断宽度。在两个无遮挡目标上实跑 0.26，与其数值一致。 |
| [EnMAP-Box](https://enmap-box.readthedocs.io/en/latest/usr_section/usr_manual/processing_algorithms/spectral_resampling/spectral_resampling_to_wavelength_and_fwhm.html) | 通过中心波长与 FWHM 设置目标，接入地理处理流程 | 本工具提供本地谱库 CLI，不处理影像立方体与 GIS 图层。 |

ENVI、SPy 文档与 SPy 源码由作者核查。EnMAP-Box 页面本次直连返回 403，相关能力沿用本批工作流研究。难点是正确区分交叠的统计权重与覆盖率，以及处理端序、单位、逐行无效值。预先登记的判伪条件在 `evidence/V0-plan.md`。V0 独立中点积分复现对称目标与范围外行为，实际结果在 `evidence/V0-output.txt`。V1 增加 ENVI/CSV 输入、整体及逐行证据输出，回归覆盖端序、精度、单位、掩码、越界及坏输入，结果在 `evidence/V1-tests.txt`。安装 `spectral==0.26` 的可选环境可执行 `python3 evidence/compare_spy.py` 复现 `evidence/V1-spy.txt`。

## 真实谱复现

Brown University RELAB 的 1991-02-04 地面测量产品 `urn:nasa:pds:relab:data_reflectance:c01ag0`，PDS4 标签 v1.1，记录 226 个 350–2600 nm 读数。标签称样品为 Taos basalt slab，原表尾注却记为 clear glass slide in transmission。此处只处理数值及单位，保留样品归属歧义。原始产品未给出逐通道 FWHM，复现明确采用 **10 nm 假设带宽**。所得数值是该带宽情景下的传感器响应预测。幅值的物理归属需回原库核对。[原始表](https://pds-geosciences.wustl.edu/speclib/urn-nasa-pds-relab/data_reflectance/bdr2/c01ag0.tab) · [产品标签](https://pds-geosciences.wustl.edu/speclib/urn-nasa-pds-relab/data_reflectance/bdr2/c01ag0.xml)

```sh
curl -fL https://pds-geosciences.wustl.edu/speclib/urn-nasa-pds-relab/data_reflectance/bdr2/c01ag0.tab -o c01ag0.tab
python3 examples/import_relab.py c01ag0.tab relab-example
python3 passband.py relab-example/relab.hdr examples/targets.csv --source-bands relab-example/assumed-widths.csv > relab-result.json
```

导入器先核对原表 SHA-256，再按产品标签给定的字节位置读取。`evidence/V1-relab.txt` 保存上述真实输入的四个波段结果。完整离线演示使用原创数据，可运行 `python3 examples/make_demo.py` 重新生成 ENVI 对。

### V2 端点语义

输入的十进制中心与宽度用于精确的单位换算和区间判断。只有单点接触时返回缺测；刚好接合的源通带算连续覆盖。回归保留 1e−11 nm 的真交叠与真缺口。[审查反例修正和验证](evidence/V2.md)
