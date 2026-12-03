# V4 · 按纸面刻线配对可见数码

[独立终审](../../docs/reviews/arts-final.md) 把中尺文字 20 与 30 的 y 坐标互换，XML 兄弟顺序保持原样。V3 仍为 4×5 给出 20，并且为 15–32 mL、±1 mL 签发了控制卡。[修复前输出](before.txt)

V4 先识别纸面上的竖直尺身、连到尺身的横刻线及实际长短，再从每个可见数字的基线、左右锚点和附近长刻线末端进行唯一配对。标准图的文字基线比刻线低 1 mm，朝外的文字锚点超出刻线末端 1 mm。对这两个量分别允许 ±0.85、±0.8 mm 的微调。长短刻线有一至两种可辨的长度。缺数、重数、远离刻线、配对歧义或沿纸面不单调都会拒绝。节点次序和两个隐藏刻度属性均不参与配对。读取器只面向已说明的静态编排子集，其他文字布局、图形遮盖及任意 SVG 重绘应重新制版、渲染核对。

| 可编辑输入与实际印样 | read 4 5 | budget 15 32 1 |
|---|---|---|
| [交换两个数码的 SVG](swapped.svg) · [已打开的 PDF 印样](swapped.pdf) | 退出 2，C 轴标数沿纸面不单调 | 退出 2，目标目录没有新控制卡 |
| [合法重排及位移的 SVG](shifted.svg) · [已打开的 PDF 印样](shifted.pdf) | 退出 0，20.4907065413 | 退出 0，可签发 |

第二个输入把中尺连同数字下移 0.75 mm，去除 data-value 和 data-labeled，再将数码、刻线分别分组并逆序。移动后图面的实际读数与原算式产生有意的偏离，从原图首尾两个数码独立推算应读 20.4907065404。[命令原始结果](after.txt)

原版与错位版还分别按 360 dpi 从 PDF 重新栅格化。在原 20 的物理位置，新字形与原 30 的二值像素差为 29，与原 20 的差为 150；原 30 的位置得到相反结果。100 dpi 预览见 [错位试样](swapped.png) 和 [合法移位试样](shifted.png)。[像素复核](pixels.txt)

## 复跑

从项目根目录执行以下命令。PDF 导出需 Inkscape，位图测量需 Poppler 与 Pillow。

```sh
python evidence/v4/fixtures.py
for n in swapped shifted
do
    inkscape "evidence/v4/$n.svg" --export-text-to-path --export-filename="evidence/v4/$n.pdf"
    pdftoppm -singlefile -r 100 -png "evidence/v4/$n.pdf" "evidence/v4/$n"
done
python evidence/v4/check.py
python evidence/v4/pixels.py
python -m unittest discover -s tests -v
python verify.py /tmp/p12-v4-probes.csv
python evidence/v3/check.py
```

23 项测试通过，包括原始 18 项及五项物理配对测试。原三套图 900 次前向检验与三种精度区间的独立反算复核通过，原版 SVG 与报告在临时目录重建后逐字节相同。数字 PDF 印样均已打开；实体打印与手持落尺依然待实物验证。
