# 梳齿纸雕剧场 · Sliceform Theatre

把梨、鱼和山脊切成可交叉插合的纸片，每片保留编号，移动 B 片另有近端箭头。可以直接打印以下作品，也可以用命令改变纸厚、节距和形体比例。

![三件正交截片纸雕的数字预演](evidence/three-portraits.png)

| 作品 | 纸片 / 配对槽 | 打印与装配 |
|---|---:|---|
| Orchard bell · 钟梨 | 12 / 31 | [4 页 A4 定位底图与印版](examples/pear/templates.pdf) · [逐片装配图](examples/pear/assembly.png) · [槽口清单](examples/pear/joints.csv) |
| Reed swimmer · 芦溪鱼 | 12 / 27 | [3 页 A4 定位底图与印版](examples/fish/templates.pdf) · [逐片装配图](examples/fish/assembly.png) · [槽口清单](examples/fish/joints.csv) |
| Folded range · 三峰岭 | 14 / 45 | [4 页 A4 定位底图与印版](examples/ridge/templates.pdf) · [逐片装配图](examples/ridge/assembly.png) · [槽口清单](examples/ridge/joints.csv) |

## 桌上的组装顺序

1. 以 A4 原尺寸（100%）打印。用尺测页脚的 50 mm 线。默认纸厚 0.38 mm，每槽全宽 0.54 mm，两片槽底的垂直余量 0.08 mm。纸材差异较大，可先用边纸试剪一对槽。
2. 沿黑色闭合外轮廓剪出每片，槽内窄纸条一并取下。浅色短线和字样留在片上。A 片槽口向上，带 B 编号的槽口向下。
3. 将 PDF 首页的定位底图平放，站到标有 VIEWER 的一侧。把 A01 朝向自己，片内编号朝前、槽口朝上，将每张 A 片的投影对准底图同编号的实长线，用中槽对齐竖向虚线。A01 离观察者最近，后续编号由近至远。各片的浅色内横线对应同一个标高，将它们置于同一水平面。用手或工作坊夹具支托这一组，默认片中心间距为 12 mm，自定义底图会标出所选节距。纸样的横坐标向右增加。
4. B01 位于观者的最左侧。拿起 B 片，使槽口朝下、印字面朝观者右手边，片上的实心三角指向自己。三角旁印着 NEAR，窄片上简写为 N。保持这个方向，从上方对准与它相交的 A 槽，沿竖直方向落座。按图依次放入后续 B 片。遇阻时先提回 B 片，重核箭头、槽口和片号，按槽表核对这张 B 实际接合的 A 片，再检查纸厚。默认钟梨的 B01 只接 A02 到 A04，箭头仍指向观者。橙色表示当前下降的片，图像选取了离最终位置 11 mm 的一个瞬间。
5. 逐片加入后再解除支托。作品图与碰撞检验均为数字结果。尚待实测的项目包括纸厚公差、切口摩擦、纸桥强度、无夹具站立及整件实装。

## 生成自己的版本

Python 3.10+，NumPy、Pillow 和 DejaVu Sans / Serif / Sans Mono 字体。可选 PDF 导出需要 Inkscape 和 Poppler 的 pdfunite。随附版本使用 Python 3.12.14、NumPy 2.3.5、Pillow 13.0.0、Inkscape 1.4 和 Poppler 26.05。命令在本目录执行；输出路径取新的文件夹名。

```sh
python -m pip install -r requirements.txt
python theatre.py pear my-pear --pdf
python theatre.py fish my-fish --spacing 12
python theatre.py pear lower-pear --width 108 --aspect 0.8 --spacing 13 --thickness 0.55 --pdf
python theatre.py --help
```

生成目录中 `placement.svg` 为 1:1 俯视定位底图，`cut-*.svg` 为裁片。合并文件 `templates.pdf` 将底图放在首页，后续各页为裁片，`assembly.png` 展示放入每一张 B 片的顺序。`model.json` 记录参数、片号与检验结果。`joints.csv` 的 x、y 为 B、A 的站位，bottom、top 表示原始实体的上下边界，A_stop、B_stop 是两条相对开槽的终点。所有长度以毫米计。`--width` 设置连续造型在 x 方向的全宽，实际最外纸片由离散站位决定。`--aspect` 调整高度，`--spacing` 设定两组共同节距。

## 几何与校验

每个形体以椭圆投影和一个上下高度区间定义。钟梨的冠部偏心，鱼身在尾前收窄并于末端展开，山脊叠加三个锥形峰。生成器对截面做分段线性近似，在每个槽的两侧墙面插入精确站位。槽宽等于纸厚加总间隙；边缘或槽根纸桥过窄会指明相关片号并退出。出图前对所有正交组合求有限纸厚带内实际成品轮廓的高度包络。移动片自上方下降，其最低点在最终位置最接近固定片，故只需求最不利时刻，并包含每一中间位移。平行 B 片间距已由几何约束检查。该论证限于无变形、无旋转、固定 A 组、沿单一竖直方向移动的模型。

```sh
python evidence/v0_probe.py
python verify.py
python -m pip install pymupdf   # 仅用于独立回读 PDF
python evidence/check_pdf.py
python evidence/check_layout.py
python -B evidence/check_orientation.py
python -B evidence/check_v3_cases.py
```

复核脚本从 SVG 回读每张纸片，比较尺寸、槽壁、槽底、闭合线与毫米位置，再以打印轮廓重做扫掠。另将一处槽恢复为实体，检查能否捕捉碰撞。已保存[实测输出](evidence/checks.txt)、[PDF 页框检验](evidence/pdf.txt)、[鱼形印版页面渲染](evidence/fish-sheet.png)和[立项参照与阶段记录](evidence/research.md)。

[默认 12 mm 钟梨定位页](evidence/pear-placement.png) · [13 mm 变体定位页](evidence/pear-13mm-placement.png) · [鱼形 A01 编号与标高线局部](evidence/fish-retained-id.png) · [导出后实测距离](evidence/layout.txt)

## 交付与复验

[V3 初评](docs/review.md) · [V3 独立复验](docs/retest.md) · [V4 裁后认向与量测](docs/orientation-v4.md) · [V4 独立终审与 B05 盲验](docs/v4-review/p10-final.md)
