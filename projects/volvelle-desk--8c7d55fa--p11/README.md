# 转盘密窗 · 工作室材料查询轮

将外圈材料名转到指针下，窗中就能读到对应匣号。样刊收录八种虚构纸样，可直接打印。两页均按实际尺寸输出，先用尺核对页底的 50 mm 刻线，再按赤色剪线裁开窗面与底盘，两张印面朝上，窗面在上，中心装纸铆钉并留出转动间隙。[两页 A4 印件](sample/print.pdf) · [八档装配预览](sample/all-stops.png)

## 为自己的材料架改版

使用 Python 3 和支持所用字形的字体。Linux 可装 Noto Sans CJK SC 与 fontconfig；也可将 `VOLVELLE_FONT` 指向本机字体文件，字体集合用 `VOLVELLE_FONT_INDEX` 选择序号。排版器把文字轮廓写入印件。依赖见 [requirements.txt](requirements.txt)。

```sh
python -m pip install -r requirements.txt
python volvelle.py edit examples/cabinet.json --set 3 盐白书纸 '蓝匣 · 08 层' -o revised.json
python volvelle.py build revised.json -o my-edition
python volvelle.py check my-edition
```

编辑器支持另存、增删、移动和撤销，完整命令见 `python volvelle.py edit --help`。编译时使用新输出目录。重新打开其中的 `source.json` 可继续编辑。成品有窗面和底盘 SVG、双页 PDF、逐档预览及 CSV/JSON 校样。长标签排不进安全区域时，编译器指出失败并保留输入。

## 如何核对漏字和串档

`proof.py` 从导出的部件读取并渲染实际字形，按装配角度转动底盘，检查应显示的墨迹、异档墨迹及窗口余量。示例八档全部通过，最小选中墨迹余量为 1.426 mm。当前记录还包含故意错位的行、意外漏入的墨迹、2 mm 窗口和过长行的反例。数字校验覆盖纸面几何，实体厚度、轴松紧和打印缩放须在装配时确认。[逐档数据](sample/proof.csv) · [反例结果](evidence/v3-regressions.json)

```sh
python tests/flow.py
python tests/regressions.py
```

负责人按实际制表和纸艺工作坊的使用情境选择两盘结构。背景及同类工具比较见[设计目标](docs/design.md)与[三项参照](docs/references.md)。样刊条目和制图程序由本批制作。

独立评审在实际 PDF 中发现窗框底边缺失。现已显式闭合该边，并在 `check` 中检查成品 PDF 四边的剪线墨色。另以 Poppler 在 254 dpi 渲染，每边取五处样点，旧样刊底边 0/5，新样刊四边均为 5/5。安装 Poppler 后可运行 `python tests/printed_edges.py sample` 独立复查。[成品剪线实测](evidence/printed-edges.txt)

[独立评审、问题处理与复验](reviews/README.md)
