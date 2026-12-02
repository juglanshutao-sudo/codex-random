# Screen Rake · 排线制版

将一张照片或灰阶画稿转成单色钢笔排线。画者挑纸幅、笔尖和排线方向，编辑制版配方，再导出按方向分层的毫米制 SVG。每条路径是一笔可以实际走完的直线。附图是从随附 SVG 经 Inkscape 栅格化的纸白校样。

![《北岬灯》钢笔排线数字校样](examples/headland-proof.png)

## 动手制版

需要 Python 3.10+、Pillow 11.3+、NumPy 1.24+。Inkscape 只用于打开 SVG、制作纸白校样及执行栅格验收。已使用 Python 3.12.14、Pillow 13.0.0、NumPy 2.3.5 验证。

```sh
python -m pip install -r requirements.txt
python screen_rake.py render examples/headland.rake.json my-print.svg
python screen_rake.py init my-photo.jpg my-photo.rake.json
python screen_rake.py render my-photo.rake.json my-photo.svg
```

用文本编辑器修改 JSON，再运行最后一行。配方通过相对于自身的路径引用图像，可把两者放进同一文件夹一同保存或移动。支持 JPEG、PNG、PGM/PPM 和 WebP，导入时依 EXIF 转正，以白纸合成透明像素，彩色图像转为灰阶。预览时按 SVG 的实际文档尺寸打印或在矢量软件中以毫米检查；以载入软件支持的方式选择绘图机，按角度图层逐层输出。

```sh
inkscape my-photo.svg --export-filename=my-proof.png --export-width=1600 --export-background=white --export-background-opacity=1
```

| 配方字段 | 用法 |
|---|---|
| `paper_mm`、`margin_mm` | 宽高及四边最小留白，等比居中装入原图。最后一个半笔宽留给圆形笔帽。 |
| `nib_mm`、`spacing_mm` | 笔在目标纸上的实际墨线粗细、相邻候选线的法向间距。线距至少等于笔宽。 |
| `angles_deg` | 1 至 8 个不同方向，按明部至暗部排序。在页面坐标内，0° 向右，90° 向下。 |
| `black_point`、`white_point` | 输入灰值 0–255 的黑白端点。小于黑点压至最大墨量，大于白点留纸。 |
| `gamma` | 对归一化黑度做指数变换；高于 1 时中间调更浅。 |
| `min_stroke_mm` | 放弃短于此值的笔划，可清理噪点，也会消除微小细节。 |
| `sample_mm` | 沿线寻找灰阶过渡的最大采样步长。较小值更容易保留窄缝。 |
| `route` | `short`（默认）沿同层局部反转路径序列，选择空行更短的方向；`scan` 保留交替扫线，便于对比线路。 |
| `title`、`image`、`format_version` | 作品名、图源、配方版本 1。 |

同一张纸上，先用笔画一条线测量墨宽，再决定线距。加大线距会拉大纹理，也降低满版可达到的暗度。对细线稿，先缩小采样步长并降低最短笔划，再改变纸幅。数字近似假定理想不透明黑墨与白纸，实际纸张、渗墨、笔尖角度须由使用者校正。

## 排线怎样保住灰阶

设笔宽与线距之比为 (r)，共有 (n) 个角度。假定各层墨迹大致独立，画满前 (j) 层的面积比例为 (1-(1-r)^j)。输入黑度先映射到整组排线可达到的范围。每层只负责尚可盖住的那部分白纸。每十六条平行线使用一次低差异顺序分配阈值，相邻阈值分布在不同线位。一条线上的阈值固定，平坦灰区能留下长笔划；跨入亮区才提笔。沿线双线性取样并在线性插值的阈值交点收笔。

深色面积小时，最后几度交叉线有可能完全不出现。相近角度形成的干涉纹、只有几条线宽的小面积，以及细于采样步长的图样均会偏离理想覆盖模型。预览中可隐藏不同图层检查贡献。统计中的 `draw_mm` 只累计落笔长度，`between_paths_mm` 累计相邻笔划间的直线空走距离，包含换层行程，起点与回家行程除外。

## 示例与验收

原创示例《北岬灯》由灰阶纸面、礁石、塔身及海面反光构成；脚本内的固定随机种子只控制波纹，无外部图像或字体。原始画稿、配方、导出的 SVG 和纸白校样均在 [examples](examples/)。

```sh
python -m unittest discover -s tests -v
python evidence/check_tones.py
python evidence/check_route.py
python evidence/v0_probe.py
```

九阶灰楔的验收代码从头生成输入，经 CLI 导出 SVG，再交由外部 Inkscape 栅格化，裁去边缘后逐块测量墨量。测试还检查笔帽不越界、方向、白色分隔带、工作目录变化、透明图、16 位 PNG、失效配方保全现有输出。原始数值和阶段记录在 [evidence](evidence/)，外部工作流和技术依据见 [参照记录](evidence/references.md)。

《北岬灯》保留三层共 959 笔，优化后笔间空走从 12.037 米降至 3.320 米，降幅 72.42%。同层可局部倒转连续笔序，笔划两端随之互换；每次反转均比较两端接入行程。独立栅格化两种排序后，1100 × 860 校样的每个像素都相同。该算法限定搜索窗口和迭代次数，未证明全局最短。

当前验证覆盖数字路径和渲染。没有连接实体绘图机。项目负责人为批次 20261201-b7f31 的 P11。

## 本批独立验收

已验证源码版本 [`976cee9ddb`](https://github.com/juglanshutao-sudo/codex-random/tree/976cee9ddbe29feca61fd69ef0ae8f572d6d999c/screen-rake--b7f31--p11)。独立审查记录见 [P11-p09](../_lab/batches/20261201-b7f31/reviews/P11-p09.md)、[P11-root](../_lab/batches/20261201-b7f31/reviews/P11-root.md)。
