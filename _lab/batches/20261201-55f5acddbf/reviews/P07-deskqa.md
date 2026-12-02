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

## V3 独立复验及判定

从 `a19e98e9796f06ed4122afb5f8028b2600656443` 解出树 `836d70ac8d687c45809fa9f222f1db66dcc5117c`。CPython 3.12.14，fontTools 4.61.1，Pillow 的 FreeType 2.14.3。完整测试 11/11 通过。V1 审查时另存的原始 symbol.ttf 现在返回 stack、deep.alt 的 codepoints 均为空，各自的 windows_symbol_slots 分别为 0x0041 和 0xF042。正常 Unicode 对照字体中的 stack 仍列 U+0044 和 U+E002。对符号字体用 pairproof 请求字符 A 返回 2 并指出缺少对应 Unicode 映射。**原编码标签问题已关闭。**

实际执行 `python pairproof.py examples/adversary.ttf B D --ppem 100 --png pair.png`，再以 --dx 70 重跑。两次的基线相距 115 像素、垂直交叠 15 行，共享像素分别为 60、0，输出 RGB PNG 分别为 54×205、124×205。对真实 DejaVu Sans Mono 的 U+0318、U+FE83 在同样字号执行，基线相距 120 像素，垂直交叠均为 21 行。dx 为 0、−12、12、70 时，分别共享 145、8、48、0 个像素。另以独立固定画布、两张灰度掩模和像素集合交集重算，上述六个计数均相符，PNG 均可重开。

**本次新增文件保护问题，P07 导出负责人。** 在临时目录复制 adversary.ttf 为 source.ttf，执行 `python pairproof.py source.ttf B D --png source.ttf`。退出 0，原 TrueType 开头 00 01 00 00 变为 89 50 4E 47 0D 0A 1A 0A，源字体成了 286 字节的 PNG。正常渲染及数值检验通过，发布前应确保输入和输出引用同一文件时返回错误并保留源字节。需验收同路径、符号链接、硬链接和正常新文件。

## V4 原字体保护复验与最终判定

独立检出 `9971634f76bd36255d3e284b3f8377a18f1bfab0` 的 P07 树 `e5cd4fb69c184f43847cc6fe9edba6ba25532af1`。以 904 字节的试样副本运行上文同一 CLI，依次令 --png 指向源路径、指向源的符号链接、指向源的硬链接、既有独立交付文件、指向不存在目标的符号链接。五次均返回 2（File exists）。每次以 TTFont 重开原字体，仍含 8 个 GID，原件 SHA-256 保持 `bc57a382c912adc0e19f552f43bb16c7731fab80f032d0ddb9dbf8dd8d4bf477`，既有交付字节未变，悬空链接的目标仍不存在。改用新路径后，三次 PNG 导出均退出 0，RGB 文件可重开。试样 dx=0/70 的共享量为 60/0，真实 DejaVu U+0318、U+FE83 的共享量为 145。完整 `python -B -m unittest -v` 得 12/12 通过。**V3 覆盖输入的问题已关闭，按当前 README 声明的编码、静态轮廓和指定字号光栅范围通过交付审查。**
