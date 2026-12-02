# 转盘密窗 · 印件需修复

项目 20261201-8c7d55fa-P11，作者版本 1.0.0-rc1。评审任务 `/root/research_method`，UTC 2026-12-02，冻结提交 `7d12f64f1f3e9fc803f3b6293674a8f21badf4dd`。以 `git ls-tree -r` 核对路径，并按 Git blob 算法逐文件重新散列，对应内容复制到隔离临时目录后运行。 环境为 Linux x86_64、CPython 3.12.14、PyMuPDF 1.26.6、fontTools 4.61.1、Pillow 13.0.0 及 NotoSansCJKsc-Regular。

## 影响剪裁的成品问题

先将实际印件两页渲染并打开。封面标题、轴孔、指针、50 mm 刻线可辨，底盘八组外圈材料与内圈匣号没有明显重叠。第一页标有“剪去”的梯形窗只有赤色顶边和两侧边，底边缺少约 27.28 mm 赤色剪线。该观察先于实现阅读。用户依照“沿窗内缘中心线切掉标记区域”操作时，这一段须猜测切线，黑白打印尤其难辨。数字几何报告却称八档全部通过。此次只做印件数字显像，未制作实体样盘。

```sh
pdftoppm -r 94 -png sample/print.pdf /tmp/volvelle-plate
python -B - <<'PY2'
import fitz
doc = fitz.open('sample/print.pdf')
for item in doc[0].get_drawings():
    box = item['rect']
    if 70 < box.y0 * 25.4 / 72 < 80 and 95 < box.y1 * 25.4 / 72 < 101:
        print(item['type'], item['closePath'], item['items'])
PY2
```

窗框 PDF 路径为填充与描边，`closePath=False`，只有三条线段，起点 (258.9720, 278.2508)、终点 (336.3020, 278.2508)，单位为 PDF 点。这两个点之间缺少底边描线。94 dpi 图在 x=389 的下边界仅由白色切到米色。源 SVG 用四点 polygon 表达封闭形状；SVG 转 PDF 时少了一条描边。几何检查读取 SVG 顶点并以循环边距离计算，印件对照又采用相同的 SVG→PDF 转换路径，因此未检出此问题。修订宜采用显式闭合的实际描线或另行绘出底边，再验 PDF 成品四边中点的描线；重出预制样刊与检查记录。[实际印件](../sample/print.pdf) · [版型](../layout.py) · [校样](../proof.py)

## 编辑、编译与故障路径

```sh
python -B volvelle.py edit examples/cabinet.json --set 3 盐白书纸 '蓝匣 · 08 层' -o reviewer-edited.json
python -B volvelle.py edit reviewer-edited.json --move 3 1 -o reviewer-moved.json
python -B volvelle.py build reviewer-moved.json -o reviewer-packet
python -B volvelle.py check reviewer-packet
python -B tests/flow.py
python -B tests/regressions.py
```

独立改版后第 1 档为“盐白书纸 / 蓝匣 · 08 层”，编译和回读均返回 0，八档最小选中墨迹余量 1.426 mm。既有测试通过增删、撤销、重复名称、拒绝覆盖、过长文字，以及 3、12、16 档校样。错位行影响第 1、2 档，2 mm 窄窗使八档全失败。另将改版的 PDF 副本删去第二页，运行 check 返回 2，指出印件应为两页。需待上述赤色剪线修复、复核后再判通过。
