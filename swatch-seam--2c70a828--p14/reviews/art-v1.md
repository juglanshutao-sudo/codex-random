# P14 独立作品审查 · V1

审查人 design，2026-12-03，批次 20261202-2c70a828。审查对象为提交 `bc3a8070aef4dcdbfc1b5e29a27ee16622bc9117`。审查人未参与本项目实现。

## 首次看图

仅收到目标与三张 PNG 后，用 view_image 打开 [Tideline](../demo/tideline/proof.png)、[Lichen](../demo/lichen/proof.png) 和 [像素见证](../evidence/pixel-witness.png)，先向主智能体报告观察，随后才读说明和实现。三张图与冻结提交字节一致。

- Tideline 左侧深底主版让斜向纹流成为第一眼看到的结构。右侧把原样与带橙红标线的成图上下并排，能辨认拼块的尺度和走向。底部两个细节窗口尺度相同，纹路差异很细，读者要来回找。可以给两图边缘各加一对指向同处的短刻度，保留无标记的窗内图。
- Lichen 的纸色斑点在页面上保持了织物样片的质感，红线在浅底上很容易辨认。成图左侧数处斑点以直边收住；图像靠边的裁剪和作品本身的形状都会影响这种观感。这幅作品仍显示局部重复纹簇和截断的笔触。
- 像素见证并排给出成图与原稿，圈点、框和坐标足以定位同一处。三张样张上都未观察到文字遮挡图像或关键信息裁掉。

## 自制素材实操

Linux，Python 3.12.14，NumPy 2.3.5，Pillow 13.0。冻结版本在项目专属临时目录执行。自制 71×57 RGB PNG 的每个坐标有确定颜色。红通道为 9x 模 256，绿通道为 7y 模 256，蓝通道按 8×7 格奇偶取 32 或 209。

```sh
python -B swatch.py make weft.png ed --width 113 --height 79 --block 19 --overlap 6 --seed 84 --title 经纬样本
python -B swatch.py trace ed 112 78 --png witness.png
python -B swatch.py vary ed ed2 --seed 47 --overlap 7
# 将 ed 中的 source.png 和 edition.json 单独复制到 move
python -B swatch.py replay move reopen
```

生成、改版和搬移重开均返回 0，各有 54 块。人工打开新样张及新见证图，中文标题四字可辨。右下角输出 (112,78) 回查到块 53 的原稿 (41,30)，RGB 为 (113,210,209)。我用 NumPy 独立索引原稿，三版各 8,927 个输出像素均吻合。改版与原版不同，重开成图与原版相同。越界点 (113,78) 和已存在的输出目录都返回 2。

## 需返修的工程问题

对 1000×1000 不透明 RGB 图，以下属于公开入口接受的参数。新建成功，见证图导出失败。

```sh
python -B swatch.py make large-block-source.png small --width 8 --height 8 --block 2 --overlap 1 --seed 4
python -B swatch.py trace small 0 0 --png small-witness.png
```

原始输出为 `0 small/proof.png · 49 blocks · 8 × 8 pixels` 和 `2 swatch: x1 must be greater than or equal to x0`。目标 PNG 留下 0 字节，同一路径再次导出也会遇到占用。plates.py 的 witness 把原稿缩放到页面后，2 像素的块宽不足 1 个页面像素，右端减 1 时矩形倒置。建议保证缩略图标框至少覆盖一个可见像素，并在成功编码后发布见证图。保留真实坐标输出以区分原稿尺度与标记尺度。

复现输入、脚本、输出与独立生成的图片留在本次环境的 `/tmp/umber-p14-art-v1/`，原始命令输出为 `out.txt`。V1 两组示例和普通尺寸主流程可用。小块大原稿的见证图导出待修与独立复验。
