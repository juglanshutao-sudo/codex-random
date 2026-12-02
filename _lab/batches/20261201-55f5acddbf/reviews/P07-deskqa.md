# P07 · AscenderScope · 独立交付审查

任务 20261201-55f5acddbf-P07。独立审查者 deskqa。从 `a23ef0924700cc6bb9cb6d235c4c1b42273fd72e` 提取树 `be1531eae348a3367451a95d3a373cf01d9f74c1`。Linux、CPython 3.12.14、fontTools 4.61.1。未改产品。结论为静态轮廓几何及窗口结果通过抽查，Windows Symbol 的码点标签须更正。

## 生产文件与解析证据

执行 `python -B -m unittest -v` 得 8/8。分别用 `python ascenderscope.py FONT --format json > report.json` 审核下表文件，重开 JSON，检查原始 findings、度量及计数。

| 文件 | 扫描 / 有轮廓 | Win、Typo、hhea 越界数 |
|---|---:|---|
| 随附 DejaVu Sans Mono | 3377 / 3355 | 415、1069、415 |
| 随附八字形试样 | 8 / 7 | 2、4、4 |
| 系统 URW NimbusSans-Regular.otf，CFF | 855 / 851 | 0、327、327 |

DejaVu 文件 SHA-256 与本机独立安装的 /usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf 字节散列相同，均为 `54bf827eb99404e8f430c330ad30f063334f637eba0109b6a18d4f566a8e9dd8`。真实字体报告的首项为 GID 672、uni0318、U+0318，下边界 −767，下越界 284。项目含随附 DejaVu 许可文件与来源说明。另把 11 字节文本当作字体输入，得到退出 2 及文件头不完整提示。

用 Matplotlib ft2font 的 FreeType 2.6.1 独立载入八字形试样，设字号等于 units-per-em、72 dpi，逐 GID 加载 NO_HINTING | NO_BITMAP，再以 Path.get_extents() 求曲线边界。得到 arch 的 0..750、attached 的 −320..820、stack 的 −160..980、deep.alt 的 −390..−250。与工具 Win 窗口 [−350,900] 对照，最后两者越界分别为 80 和 40；JSON 保留的 Win 建议为 980/390。Typo 和 hhea 下两行最小有符号间隙分别为 −220 和 −160。几何交叠仍需排版软件检验着墨区域和实际字符串。

## Windows Symbol 映射产生了 Unicode 标签

**中等，P07 cmap 归属负责人。** 在私有字体复本中运行以下代码，然后执行 `python ascenderscope.py symbol.ttf --policy win --format json`。

```python
from fontTools.ttLib import TTFont
f = TTFont("examples/adversary.ttf")
t = next(t for t in f["cmap"].tables if t.format == 4)
t.platformID, t.platEncID = 3, 0
t.cmap = {0x41: "stack", 0xF042: "deep.alt"}
f["cmap"].tables = [t]
f.save("symbol.ttf")
```

进程退出 0。JSON 给 stack 标 U+0041，deep.alt 标 U+F042，实际上字库只有 Symbol 编码子表。OpenType 将 Windows 编码 0 定义为符号编码，1 和 10 分别为 Unicode BMP 和全字符集；即使符号槽落在私用区数值范围，也不能据此认定存在对应的 Unicode 映射。程序的 unicode_labels 使用 fontTools.isUnicode()，当前依赖把 Windows 0、1、10 一并纳入。设计者按 U+0041 到 Unicode 对照表修整，将定位到证据无法支持的字符。请为符号编码单独列来源，或在 Unicode 列排除，再检查混合子表中同一 glyph 的真实 Unicode 别名是否保留。[OpenType cmap 的 Windows 平台定义](https://learn.microsoft.com/en-us/typography/opentype/spec/cmap#windows-platform-platform-id--3)

本次独立核算覆盖试样所有 GID。真实生产字体抽查统计和首项，未逐字比较平台光栅结果，未测试动态实例和 GPOS。
