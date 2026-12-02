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

## 校对韩文纸名和窗面标题

排印前，程序将主标题、副标题、外圈名称和格位值统一为 Unicode NFC，再测宽、分行和选取字形。因此以完整音节或分解字母输入的「한지」印在同一位置。另存的 `source.json`、编辑历史和撤销结果保留作者原来的码点。此排版器逐个安放字体轮廓。阿拉伯文连写、双向文序和 NFC 合成后仍须按字体定位的组合标记超出当前排印能力。

`check` 从窗面中逐字核对主副标题的两种 SVG 引用，从印件自带轮廓重建标题校样，再与完整 SVG 和实际 PDF 中能看到的墨迹对照。新制版次的 `edition.json` 另存标题字形轮廓及位置的 SHA-256 指纹。旧样刊可直接复核。指定 `VOLVELLE_FONT` 或集合序号只影响制版，校对已导出的成品可以换机执行。这是源文案、制版记录和印件之间的一致性检查。三者若被同时重新制作，校样不能确认作者身份。

此次修复对应工单 `dot-v4-cedar-p11-fix r1`，起点为 Git 提交 `dc7b5d3aa60ad5e4c31f105674fb32fa4ceb7ad2`。独立脚本在 254 dpi 的 PDF 中测得两个「한지」都宽 57 像素，墨迹掩模逐像素相同。单改主标题或副标题均返回 2；用新文案重新制版可以通过。样刊原文件沿用。新增回归需要 Poppler 的 `pdftoppm`、fontconfig、Noto Sans CJK 与 Noto Serif CJK。

```sh
python -B tests/text_identity.py
```
