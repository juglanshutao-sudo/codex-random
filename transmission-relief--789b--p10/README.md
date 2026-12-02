# 港灯透光浮雕 · Transmission Relief

用阶梯片的实际透光读数，将灰度照片变为可打印薄板。可以指定从平背面或起伏面读图，并从保存的 STL 重建光照下的图像。[港灯薄板 STL](examples/harbor/plate.stl) · [阶梯片 STL](examples/wedge/wedge.stl) · [示例报告](examples/harbor/report.json)

| 原创输入《西堤港灯》 | 背光预测，提高显示对比 | 在开放光路参考下的绝对预测 |
| --- | --- | --- |
| ![西侧灯塔与东侧帆船](examples/harbor.png) | ![阶梯片校正后展开对比的背光图](examples/harbor/contrast.png) | ![按透射比显示的背光图](examples/harbor/transmission.png) |

## 从照片到 STL

需要 Python、NumPy 和 Pillow。实测环境为 Python 3.12.14，依赖具体版本见 requirements.txt。正常使用与验证均可离线。从项目目录运行以下命令，输出到新目录。

```sh
python -m pip install -r requirements.txt
python relief.py build examples/harbor.png examples/orsl_550nm.csv my-panel --width 72 --samples 60 --view flat --layer .12
python inspect_stl.py my-panel/plate.stl --at 12.4 15.8
bash verify.sh
```

将 plate.stl 按毫米导入切片器，平面位于 z=0。示例 72 × 48 mm，平背面朝观众，起伏面朝光源；保持上沿朝上，从正反两侧观察时左右会翻转。若从起伏面阅读，设置 `--view relief`。切片时使用与标定片一致的材料、成形方向、层高、填充和光源。`--layer .12` 将顶点厚度限制在 0.12 mm 的整数倍，适用于平放、Z 向调厚；相邻顶点之间是连续三角面，最终刀路由切片器生成。连续几何使用 `--layer 0`。当前运行未连接打印机或照度计，交付的是数字模型和实测数据的校正演示。

输入为 8 位灰度或 sRGB RGB 无嵌入 ICC 的图片。RGB 先线性化，再按 Rec.709 权重取亮度。最长边默认最多 96 个采样点，可调 2–150；保留图片宽高比，网格在图像底部对应 y=0。输入最多 1600 万像素。CLI 拒绝已存在的输出目录，并在新目录中成套提交结果。

## 用自己的材料标定

```sh
python relief.py wedge my-wedge --steps 1 1.5 2 2.5 3 3.5 4
```

打印 wedge.stl。用卡尺核对各平台厚度，若有偏差将实测值录入 CSV。每段平台宽 8 mm、长 14 mm，平台间为 1 mm 斜坡。表内 center_x_mm、center_y_mm 指明测量中心。固定光源、传感器位置、曝光及遮光，测遮挡时的 dark、空光路 open、各平台 signal。仪表读数须与入射光通量线性相关。重复厚度可追加行，程序按各自的暗场和空场归一化后取中位数。至少两个不同厚度，所有中位透射率必须随厚度严格递减；平台过暗、读数反转或打平时需要复测。将填好的 readings-template.csv 作为 build 的第二个参数。

用 T=(signal−dark)/(open−dark) 和 D=−ln(T)，在相邻厚度之间线性插值 D，再反演所需厚度。只在已测厚度范围内工作。默认 `--tone fit` 把线性照片的黑白端点映射到实测阶梯片暗亮端；`--tone absolute` 把输入线性亮度当作相对于空光路的目标 T，并将超出范围的值裁到端点。两种模式均报告饱和点数、裁切损失，以及层高与网格写入后的平均和最大偏差，误差单位为透射率百分点。报告的亚微米级数值来自文件往返，制造精度须另作实物测量。

STL 重开检查读取二进制面片，焊接精确重复的顶点，检查有向边、零面积面、存储法向、欧拉数与有符号体积，重组每个网格位置的上下表面。独立命令 `--at X Y` 与三角面求交，可在格点外测量。前向照明使用重开的高度和三角面插值。`transmission.png` 表示相对空光路的亮度，`contrast.png` 将材料自身范围展开以便辨认。`relief-light.png` 为起伏面斜光渲染。

## 数据出处与能力边界

Hamp 等人在均匀光源前放置多厚度试片并在对侧测量光谱，研究指出材料散射会使单指数外推失准。本项目从作者公开的白色 Novamaker PLA 光谱中提取 550 nm 的一个空光路读数和四个厚度读数，沿用作者工作表的样品与参考读数之比，dark=0 表示不再二次扣暗。原始数据对应 1、2、3、4 mm，分别透过约 26.97%、18.29%、16.57%、15.32%。这是作者的实物测量，本项目未另行实物验证。单一波长无法预测任意白色 LED、相机响应或色彩，散射引起的横向模糊也未建模。插值误差通过依次留出内部厚度检查，2 mm 的预测高 2.843 个百分点，3 mm 高 0.173 个百分点。[研究论文](https://doi.org/10.1364/AO.427525) · [固定版本原始目录](https://github.com/ShannonHamp/ORSL_3D_Materials_Testing/tree/a76cf37269442e357396025188233d540ad5721d/Data/PLA/White)

`python examples/import_orsl.py rebuilt.csv` 可联网重取五个数字并核对原始 Git blob；日常使用只读随附 CSV。原始仓库未展示单独的数据许可证，项目只列必要观测事实与出处，未打包原谱、作者图表或软件。港灯图、建模程序和演示为本项目原创，采用 MIT 许可，详见 LICENSE。

## 参照与取舍

- lithoform 给出 Beer–Lambert、封闭几何与背光模拟，并以有向边和有符号体积检查内外。这里改用用户的阶梯片，额外量出导出件的厚度；仅支持平片，参考实现还支持曲面。[JesseRWeigel/lithoform，MIT](https://github.com/JesseRWeigel/lithoform)
- robbyHuelsi/lithophane 提供宽度、底厚、深度及边框参数，也说明了切片和填充。这里呈交校正片的测点和原始信号入口，当前没有边框建模。[robbyHuelsi/lithophane，MIT](https://github.com/robbyHuelsi/lithophane)
- MekaElectronics 支持 STL/3MF、线性和 Beer 曲线、图像处理以及可旋转预览。本工具只导出平板 STL，将重点放到测量范围、量化误差和正反面读图。三个参考仅用于比较设计，未引入其代码。[MekaElectronics/Lithophane-Generator，GPL-3.0](https://github.com/MekaElectronics/Lithophane-Generator)

项目负责人 /root/p10。阶段结果及验收依据见 [迭代记录](evidence/iterations.md)，源码和样本绑定见 [校验清单](evidence/source.sha256)。

## 网格是否保留了原作细节

预览的宽高由重新打开的 STL 的毫米尺寸确定。节点误差只度量网格锚点；`preview_mae_pp` 和 `preview_p95_pp` 则把三角面内部的模拟透射与原图在同一物理比例下的线性亮度目标比较。两项均以透射率百分点计。细条纹即使在降采样时被平均掉，也会出现在空间误差指标与[误差图](examples/harbor/spatial-error.png)中。此比较仍未建模实际打印中的散射与光程偏差。

[查看独立审查、修订和复验记录](REVIEW.md)
