# 透光浮雕制版 · 夜鹭

把灰度图变成具有实际毫米尺寸的透光浮雕。用自己的厚度阶梯测得材料曲线后，程序为每个采样点寻找能产生目标亮度的厚度，并在原图坐标上标出超出材料可达范围的像素。

![夜鹭浮雕的 STL 斜光渲染、从 STL 厚度重建的背光预测，以及七阶示范曲线](demo/proof.jpg)

[浮雕 STL](demo/heron/panel.stl) · [七阶标定片 STL](demo/staircase.stl) · [机器可读报告](demo/heron/report.json) · [背光预测 PGM](demo/heron/predicted.pgm) · [原尺寸裁切位置图](demo/heron/clipping.png)

## 用附带样本制版

需要 Python 3.10+ 、NumPy 和 Pillow。以下命令从项目目录运行。最后一个位置参数应为尚未创建的输出目录。

```bash
python -m pip install -r requirements.txt
python src/litho.py examples/night-heron.pgm examples/illustrative.csv my-plate --width-mm 78 --z-step-mm 0.1
```

输出目录包含 `panel.stl`、`predicted.pgm`、`clipping.png` 和 `report.json`。裁切图与输入尺寸、方向一致。深蓝为过暗，灰绿为可达，琥珀色为过亮。报告中的 `clipping_map.rgb` 提供三类像素的精确 RGB 值。判别比较原始线性目标与有效区间，包含两个恰好可达的端点；厚度量化后预测灰度相同的像素仍可能有不同归类。浮雕的平面背侧在 Z=0，从 +Z 方向看时，+Y 朝向原图上方。STL 本身没有单位，在切片软件中以毫米导入。指定 `--height-mm` 可独立改变高度，省略时 X、Y 两个方向的网格间距相等。

## 录入自己材料的测值

1. 用最终材料、铺层方向、层高和密实结构打印七阶试片。试片从薄端到厚端依次为 0.8、1.2、1.6、2.0、2.4、2.8 和 3.2 mm，每阶的测量面为 10 × 14 mm。若实际厚度有偏差，将实测厚度填入表内。
2. 用实际灯具照亮试片，锁定照度和相机曝光。在各阶中心取小块均值以避开边缘散射。另记录同一布置的遮光参考和开口参考。信号必须来自线性输出的仪表或经线性化的相机数据；使用同一通道。若传感器读数达到满量程，先降低曝光再复测。
3. 将厚度和信号写成两列 CSV，格式见 [读数样表](examples/synthetic-readings.csv)。示例的遮光参考为 20，开口参考为 1020，以下命令产生归一化标定表。
4. 将自己的灰度 PGM 和标定表传给制版命令。交付几何前查阅报告中的 `clipped_dark` 和 `clipped_bright`；其区域对应图像中低于或高于材料可达亮度的采样点。

```bash
python src/profile.py examples/synthetic-readings.csv --dark 20 --open 1020 > my-curve.csv
python src/litho.py examples/night-heron.pgm my-curve.csv my-second-plate --width-mm 78 --z-step-mm 0.1
```

透光率为 `(读数 − 遮光参考) / (开口参考 − 遮光参考)`。已有透光率时可直接填写 `thickness_mm,transmission` 两列。厚度为严格递增的正数，透光率在 0 到 1 之间且整体随厚度下降。局部平台允许存在，恰好命中平台时选择薄端，低于平台则从厚端向下一测点插值。透光率回升或整条曲线无变化时，工具提示重新检查读数。

## 灰度、厚度与预测

标准 PGM 默认按 BT.709 解码为线性亮度，`--encoding linear` 用于数值即线性亮度的测量图。程序接受单张 P2 或 P5、最高 16 位的 PGM，以每个输入采样点为一个网格顶点。至少需要 2 × 2 个采样点，完整网格最多 262,144 点。大图应先按预期打印细节重采样。

反演在相邻测点间分段线性插值。指定 `--z-step-mm` 时，仅允许标定范围内的整层厚度，在相邻两档中选择透光率误差较小的一档。这一参数描述的是平放打印的厚度分辨率。若立印，厚度方向由平面线宽与路径控制，应按实际工艺评估，省略此参数可生成连续厚度顶点。点间的三角面连续过渡。报告中给出实际网格间距，方便对照喷嘴和切片设置。

顶面、四周侧壁和共边的平底形成一个定向闭合壳体。正向预测由输出顶点厚度在相同曲线上取值，得到每个像素相对于开口参考的透光率，再用输入采用的编码保存 PGM。照片、曲线、背光不均匀、散射、内部填充及打印误差都会影响实物结果。源图和预测图都用绝对开口参考，输出保留亮度端点的损失。

## 示例结果

《夜鹭》为本项目原创灰度插图。示例曲线和读数均为合成数据。制品已用 VTK 和 Blender 独立打开，已完成数字渲染，**实物未打印、透光率未实测**。

| 指标 | 已运行样本 |
|---|---:|
| 实体尺寸 | 78 × 103.5 mm |
| 最薄／最厚 | 0.8 / 3.2 mm |
| 网格步距／厚度量化 | 0.75 / 0.10 mm |
| 采样点／三角形 | 14,595 / 30,156 |
| 过暗／过亮／范围内 | 1,977 / 1,202 / 11,416 像素 |
| 全图／范围内线性亮度 RMSE | 0.02581 / 0.01051 |
| 导出 STL 的独立读回 | 一个连通壳体，45,234 条边各有两个方向相反的面 |
| 回读亮度与导出的预测图 | 14,595 个采样点逐像素相同 |

## 复核

```bash
python tools/test_cli.py
python evidence/endpoint-probe.py
python tools/check_clipping.py
# 以下可选步骤需额外安装 requirements-audit.txt 中的 Python 包
python tools/inspect_stl.py
# 重做斜光几何渲染与制版样张，需 Blender 4.3 与 Noto CJK 字体
blender -b --python-exit-code 1 -t 4 -P tools/render_blender.py
python tools/proof_sheet.py
```

[项目参照](registration.md) · [实际阶段与差距](evidence/stages.md) · [独立网格检查](evidence/mesh-inspection.json) · [CLI 测试](evidence/cli-tests.txt) · [端点与非整层回归](evidence/v2-endpoint-fix.txt) · [裁切图逐点回读](evidence/v3-map.txt) · [模型渲染](evidence/studio.png) · [从 STL 恢复的预测图](evidence/stl-readback.png)

标定片源文件为 [OpenSCAD 脚本](examples/staircase.scad)。需要改阶数或厚度时可直接编辑其参数，再导出 STL 并使用对应的实测数据。夜鹭的[矢量原稿](examples/night-heron.svg)与[直接可用的 PGM](examples/night-heron.pgm)均已附带。

## 交付与复验

[初评](docs/review.md) · [修正后的独立复验](docs/retest.md)
