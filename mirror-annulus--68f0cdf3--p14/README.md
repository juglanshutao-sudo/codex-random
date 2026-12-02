# 圆镜摹印 · Mirror Annulus

把一幅画变成一张可以真尺寸打印的弧形版画。从指定眼位看竖直的圆柱镜，弧形图案在镜中还原为原画。适合为手边已有的镜筒做一套课堂材料或光学版画。

| 纸上的《芦边翠鸟》 | 按指定视点从 PDF 回读 |
| --- | --- |
| ![翠鸟版画纸样及镜筒定位圈](evidence/kingfisher-sheet.png) | ![独立栅格化最终 PDF 后计算出的翠鸟镜像](evidence/kingfisher-readback.png) |

直接取用两张 A4 横向纸样：[芦边翠鸟](evidence/kingfisher/plate.pdf) · [夜航鹦鹉螺](evidence/nautilus/plate.pdf) · [鹦鹉螺镜像](evidence/nautilus/mirror.png)。

## 打一张，看进镜里

1. 用 A4 横向、100% / 实际大小打印 PDF。量右下刻度线的两端，间距应为 20 mm。纸完全铺平，带“VIEW FROM THIS EDGE”的一边朝自己。
2. 把外径 **54 mm**、可用镜面高度 **82 mm 或以上**的竖直圆柱镜置于虚线圈内，镜轴对准十字；反光膜应贴紧光滑直筒，接缝朝背面。
3. 从镜筒轴心向自己水平量 **255 mm**，并在该位置离纸 **180 mm** 高处单眼观察，朝镜子正面距纸约 **32 mm** 的点看。鸟喙应向右，尾巴朝左下。距离从轴线量起，眼睛投影通常落在纸外。

## 为自己的镜筒出图

Python 3.10+。本次实测 Python 3.12.14、NumPy 2.3.5、Pillow 13.0.0、ReportLab 4.4.9、PyMuPDF 1.26.6。命令从本目录运行，输出写入新目录，避免覆盖已有版本。

```bash
python -m pip install -r requirements.txt
python mirror.py --example nautilus --out my-nautilus
python mirror.py --input examples/kingfisher.png --radius 33 --mirror-height 95 --distance 300 --eye-height 220 --paper a3 --dpi 200 --out my-a3
python verify.py my-a3 examples/kingfisher.png --proof a3-readback.png
python -m unittest -v
```

| 设置 | 对纸样的作用 |
| --- | --- |
| `--input` 或 `--example` | 自有 PNG/JPEG 等 Pillow 可读图，或内附两幅原创画。读取 EXIF 朝向与透明度，白底合成，保持画面比例。最大输入 2400 万像素。 |
| `--radius`、`--mirror-height` | 以毫米输入镜筒外半径和有效反光高度。使用直径读数时先除以二。 |
| `--distance`、`--eye-height` | 镜轴到眼的水平距离、眼至纸面的垂直高度。 |
| `--aim`、`--frame-width` | 画面中央落在正面镜壁上的高度、垂直中央视线的画框宽度，均为毫米。细长竖图或矮镜可减小宽度。 |
| `--paper`、`--center X Y` | 横置 A4、A3 或 Letter。X 从纸左边缘量，Y 从顶边量，控制筒轴位置。 |
| `--dpi` | 纸面图层每英寸 72–360 个采样，默认 150。精细图案可用更高分辨率。 |

`plate.pdf` 是可打印原件。`mirror.png` 按设定视点从纸面颜色反射回读，缺失处显示斜纹。`visibility.png` 以颜色标出缺失原因，`report.json` 给出每类采样数、画框覆盖率、像素误差、连续坐标误差以及颜色表。可见率是在最长边 620 像素的目标画面上统计的比例，与上墨面积不同。

| 图例 | 含义与调整办法 |
| --- | --- |
| 米白 / visible | 该视线能经镜面到达可印画纸。 |
| 深蓝 / miss_mirror | 越过镜体侧面；可缩窄画框。 |
| 蓝绿 / below_base | 所求镜点落在镜底下方；提高取景中心或缩小画框。 |
| 赭色 / above_rim | 镜点越过筒顶；加高镜筒、降低取景中心或缩小画框。 |
| 紫色 / miss_ground | 反射光线未向纸面行进；降低取景中心或缩小画框。 |
| 金黄 / outside_print_area | 射线落在纸外或保留的页边；可换大纸或移动筒位。 |

若想得到有缺口的对照版，运行 `python mirror.py --frame-width 42 --aim 34 --out wide-proof`。已有[可见性图](evidence/wide/visibility.png)与[回读](evidence/wide/mirror.png)可供比较。命令在完全无可见像素时也保留诊断资料。

## 如何知道镜像确实来自纸样

纸样逐像素求纸点经镜壁到眼睛的可见最短光路；镜像用另一套算法，从眼位向有限圆柱求交再追踪反射到纸面的射线。可用 `verify.py` 让 PyMuPDF 重新打开成品 PDF，按照其实际毫米大小重新栅格化，核对输出文件和源图的对应关系。新版生成时把纸样 PDF 指纹写入报告，复核首先核对源图和 PDF，再独立测量印件中的圆心、圆直径及 20 mm 刻度尺。程序还从渲染像素确认定位虚线与刻度尺可见。同尺寸空白页、被遮住的尺和局部抹白等错误都会给出原因并以状态码 2 结束。旧格式报告仍可进行几何及图像复核，结果中的 `pdf_identity: legacy_unrecorded` 表示缺少历史 PDF 指纹。报告与文件应成套保留。

默认印前质量门槛是可见区域平均绝对色差不超过 12/255、8×8 分区中最差分区不超过 45/255。这两个值是本项目的可调印前标准。精细图案可提高出图 dpi 再比较；可通过 `--max-mae`、`--max-tile-mae` 明确调整。全部看不见时复核失败；需要一幅完整图时使用 `--min-visible 1`。通过时退出 0，并列出本次门槛、实测值及 `verdict: pass`。例如：

```bash
python verify.py evidence/a3-nautilus examples/nautilus.png --min-visible 1
```

| 成品实测 | 可见目标点 | 最差分区色差（0–255） | 复核 |
| --- | ---: | ---: | --- |
| A4 翠鸟 / 外径 54 mm | 341620 / 341620 | 2.62 | [全页与光路](evidence/kingfisher-verify.json) |
| A3 鹦鹉螺 / 外径 60 mm | 341620 / 341620 | 2.61 | [A3 纸样](evidence/a3-nautilus/plate.pdf) · [数据](evidence/a3-nautilus-verify.json) |
| Letter 翠鸟 / 外径 48 mm、筒轴偏心 | 341608 / 341620 | 3.58 | [Letter 纸样](evidence/letter-kingfisher/plate.pdf) · [满幅门槛拒绝记录](evidence/letter-strict.txt) |
| A4 宽幅翠鸟 / 外径 54 mm | 333996 / 341620 | 3.60 | [宽幅数据](evidence/wide-verify.json) |



《翠鸟》样例的 341620 个目标采样全部可见，独立比较 783 个路点，最大画框坐标残差 1.75×10⁻⁷ mm。180 dpi 渲染最终 PDF 后，可见区域 RGB 平均绝对误差约 0.75（满量程 255）。光路几何正确仍会受纸面像素分辨率影响，实际打印、镜膜曲率、表面光泽和双眼视差均未经实体实验。两张精选样图均已查看最终图像。详见[复核原始数据](evidence/kingfisher-verify.json)、[需求与方法](docs/design.md)、[阶段记录](docs/iterations.md)及[最终测试](evidence/v3-tests.txt)与[错误样本的实际退出状态](evidence/v3-challenges.json)。

代码、原创 SVG 和示例图按 [MIT](LICENSE) 提供。打印件使用的 Vera 字体子集另遵 [Bitstream Vera 许可](docs/Vera-license.txt)。运行无需账号或外部服务。
