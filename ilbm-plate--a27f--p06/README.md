# ILBM Plate · 位平面复原台

从一张 Amiga 索引色 ILBM 导出原始调色板 RGB、逐像素遮罩和位平面来源。档案员可以检查透明笔刷，也可以沿扫描行回到源文件的特定字节。命令行使用 Python 3.10 或更新版本，仅依赖标准库。

![同一个原创海岬灯塔笔刷的原始 RGB、黑色不透明区域和棋盘格合成](evidence/headland-proof.png)

## 复原一张图

在项目目录运行以下命令。第二个参数是位于现有父目录下的新目录。

```sh
python3 plate.py examples/headland-brush.ilbm restored-headland
python3 -m unittest -v
```

样例有 81 × 46 个像素，三个位平面加一个遮罩平面。程序报告 2,565 个不透明像素。原图、输出和样例生成器一起提供，第一次使用无需下载。

| 文件 | 如何使用 |
|---|---|
| `color.ppm` | P6 格式。保留所有位置的原始 CMAP RGB，包括透明像素下方的颜色，不应用色阶拉伸。 |
| `opaque.pbm` | P4 格式。黑色（位值 1）代表不透明，白色（0）代表透明。作为通常的灰阶 alpha 使用时对灰阶值取反。 |
| `provenance.json` | 含源文件和输出 SHA-256、BMHD 尺寸和宽高比、CAMG、原始调色板及其频数、块和每条位平面行的字节范围。每行摘要包括该行的字对齐填充，坐标起点为左上角。 |

已有输出目录会触发错误。先完整解码并验证输入，再用同一父目录内的暂存目录发布成组输出，失败返回状态码 2。检查生成的表单可从 [随附的真实导出](evidence/headland) 开始。

## 从坐标查回磁盘上的位

```sh
python3 trace.py examples/headland-brush.ilbm evidence/headland 52 13
python3 plate.py examples/trace-pair/indices-01.ilbm restored-01
python3 trace.py examples/trace-pair/indices-01.ilbm restored-01 0 0
```

坐标从左上角 (0,0) 起。第二个样本在 (0,0) 输出索引 0、RGB 18/52/86、不透明。改用 `examples/trace-pair/indices-10.ilbm` 导出到另一个目录，同一位置的索引变为 1。两图的 RGB、PBM 和索引频数相同。实际分辨依据是原文件偏移 88 字节中的第 7 位，两个原字节分别为十六进制 40、80。[重复色样本的两份完整追溯记录](evidence/trace-pair.json)

追溯器核对原文件和两个导出文件的 SHA-256，按源 BODY 重建到目标行的边界，再核对该行每个平面的来源区间和解包摘要。JSON 输出给出来源值字节偏移、位号（最低有效位为 0）、包区间以及 CMAP 表项偏移。重复段的多个像素可能共用一个来源值字节。工具重新读取 PPM/PBM，逐项核对选中坐标的 RGB 和不透明位。该命令一次审查一个像素；ByteRun1 的靠后扫描行需要从 BODY 起点顺序定位。[灯塔窗口像素的追溯记录](evidence/lighthouse-pixel.json)

## 位平面和透明度

一条存储平面行的字节数为 `2 × ceil(width / 16)`。同一 y 依次写颜色平面 0 到 N−1，独立遮罩排在该行最后一个位置；随后才是下一条扫描行。字节中最高位对应最左像素，平面 0 贡献颜色索引的最低位。ByteRun1 的字面量和重复段最多扩展到当前平面行末，控制字 128 不产生输出。位平面行末填充、PBM 每行字节填充和 IFF 奇长块末尾的对齐字节，分别处理。

支持 1–8 色平面、单帧、单一全图 RGB 调色板、原始或 ByteRun1 BODY。无透明信息时遮罩全黑。透明索引按索引比较，即使两个表项的 RGB 相同也能区分。独立遮罩直接解释每位。若图像确实使用缺失的调色项，会给出第一个像素的位置。

CAMG 明示 HAM（含 HAM6）、EHB 或双 playfield，或者含 DYCP/CTBL 动态 HAM 标记、逐行换色、直接色或动画差分块时拒绝导出。缺 CAMG 的六平面输入可能为早期 HAM6/EHB，按歧义处理。普通蜡笔色循环元数据作为块记录，导出静态初始调色表。转换保留源像素网格，显示宽高比记在清单中。单张输入上限 128 MiB、2,000 万像素、20 万条位平面行。

## 实际需求和参照

- AmigaOS 的格式说明专门指出，忽略笔刷或模板中的遮罩平面会使后续行错位，它也明确了逐平面行压缩、历史显示模式和存档用途。复原台将扫描行偏移公开，便于定位这类问题。[AmigaOS ILBM 规范](https://wiki.amigaos.net/wiki/ILBM_IFF_Interleaved_Bitmap)
- Netpbm 的转换器已提供图像与独立 PBM 遮罩的导出路径。这里沿用黑色不透明的方向，并将其作为参考实现实际运行。[Netpbm ilbmtoppm 手册](https://netpbm.sourceforge.net/doc/ilbmtoppm.html)
- AmigaFFH 作者提供实际 IFF 样例和从旧位图转到现代 raster 的流程，还举例说明重新解释 IFF 后调色项顺序可能变化。保留调色项编号和源字节偏移有助于复查，是本项目据此提出的设计推断。[AmigaFFH 手册](https://cran.r-universe.dev/AmigaFFH/doc/manual.html)

## 证据和重跑

两份使用手算平面行构造的 17 像素宽校准图检查末列、填充、重复 RGB 和两种透明语义。海岬笔刷由本项目绘制，既有字面量也有重复段。再用 AmigaFFH 的 320 × 200 实际输入复核。FFmpeg 与 Netpbm 对四个输入共 67,794 个像素的 RGB 和 alpha 均与导出文件的独立重读结果一致。这里度量的是这四个样本。具体输入哈希、版本和逐图差异数见 [互操作记录](evidence/interop.json)。

```sh
python3 examples/make_samples.py
python3 -m unittest -v
# 下列交叉检查需要 Pillow，以及 PATH 中的 FFmpeg 或 ilbmtoppm
python3 interop.py
# 两个参考工具都可用时，包含 AmigaFFH 原样本
curl -fL https://raw.githubusercontent.com/cran/AmigaFFH/19c650ad34617aea561b88d1203d8a35309743e0/inst/ilbm8lores.iff -o ilbm8lores.iff
python3 interop.py --require-both examples/*.ilbm ilbm8lores.iff
```

原样本 SHA-256 为 `24c1006cf046b9f777e866b7d0c35bbc3d7aa94931e87f85e35b23ee73ef13f8`。Pillow 仅用于外部验收和预览。项目负责人为本批次 P06，目录为 `ilbm-plate--a27f--p06`。[迭代和验收](docs/iterations.md)
