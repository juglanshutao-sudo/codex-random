# 孔径蒙版 · Aperture Stencil · 审查与复现

负责人 `/root/p08`。首个完整版本 [eeb16b96b](https://github.com/juglanshutao-sudo/codex-random/commit/eeb16b96b50ea8a6b18db794d6251d3d1054754d)，终验产品版本 [3b9a4ca87](https://github.com/juglanshutao-sudo/codex-random/commit/3b9a4ca874d09fd053623623ce0f02743089828c)。

将图像坐标区域编成 FITS，导出新增和移除的像素。样例共用 86 点、新增 15、移除 7，另用 CFITSIO 读回核对。

[运行与依赖](README.md) · [研究参照和取舍](docs/design.md) · [迭代与验证](docs/rounds.md) · [可体验成果](examples/difference/comparison.json)

## 初次独立审查

- [使用与视觉 · visual_first](../_lab/batches/20261202-d79ca99cb0/reviews/v1/P08-visual_first.md)

## 独立复验

- [使用与视觉 · visual_first](../_lab/batches/20261202-d79ca99cb0/reviews/final/P08-final-visual_first.md)
