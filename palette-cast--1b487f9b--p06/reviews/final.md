# P06 独立终验

交叉评审人 `/root/reproduce`，未开发本项目。冻结提交 `3e79f1e1d7ab0c2bde9e0b11beed3809ee5e77d1`，项目树 `1bf2c6ed82bf4a084cd985f0c331c1002a43bdbe`，由 Git 导出至 `/tmp/reprod41final/p06`。环境为 Python 3.12.14、fontTools 4.61.1、Pillow 13.0.0、系统 FreeType。全部输出字体仅写入临时目录。

## 样张盲读与透明度

先打开 foreground-proof.png，后看原 specimen.png 与实现。新图注明 P0、背景和字号固定；逐行看，sound 内部的小方块、shoal 下方的小方块都由暗绿变红，其余图形与 beacon 完全相同。原样张适合看两套配色的总体效果，新样张能直接读出宿主前景的影响。单凭合成图不能读出调色板条目的原始 alpha。

运行 `python -B /tmp/reprod41final/new06.py`，独立裁出两排各三个图块并逐 RGB 像素比较，变化为 208、208、0。另由相同字体在透明 RGBA 画布重新生成三图形，固定背景后比较两种宿主色。宿主 alpha=255 与 128 时各得到 208、208、0；alpha=0 时三者都是 0。这验证了真实字形中的前景继承和宿主完全透明时的实际显示。

## CLI、原始记录与回归

- `python -B palette_cast.py samples/soundings.ttf --slot 1 --palette 1` 输出 Lens #95CAEADC、物理记录 5、sound@1、shoal@0、beacon@1。`python -B tools/freetype_oracle.py` 独立列出 sound 与 shoal 均含 65535 前景，beacon 两层槽号为 0、1。两套 Lens 颜色的 alpha 分别为 204 与 220。
- `python -B palette_cast.py samples/soundings.ttf --record 4` 输出 #E7DDBCFF、P0/S4（无引用）、P1/S0（sound@0、beacon@0）。评审脚本按 SFNT 目录读取原始 CPAL，两个起点是 0、4，记录 4 的 BGRA 字节为 (188,221,231,255)。P0/S0 与 P0/S2 各自的 BGRA 虽然相等，物理记录分别为 0、2。
- 用 fontTools 解码 COLR/CPAL 后另存，再经同一 CLI 读取。保存后 P1 的起点由 4 移到 5，Lens 由记录 5 移到 6，RGBA 与三处引用保持一致。对原字体去掉最后 1030 字节，退出码为 2、stdout 为空，stderr 明确报告 `SFNT.COLR: [1732, 1788) exceeds 846 bytes`。
- `python -B -m unittest discover -s tests -v` 七项全过，包括共享记录、无引用记录和坏输入。

结论：V1 的视觉归因与物理色记录反查两项在复验范围内通过。图像测试覆盖本机 FreeType/Pillow 与随附字体，未检验其他排版引擎和商业字体。
