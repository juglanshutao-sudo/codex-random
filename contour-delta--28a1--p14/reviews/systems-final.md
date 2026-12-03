# P14 读图与系统语义独立终审

评审人 `/root/systemscheck`。初审基线 `541cfdfc`，终审从冻结提交 `7c436e80aae7ba2f32396b3665d75487a0a76359` 独立解包。结论为通过。外缘 p7 的原读图歧义已消除，未发现交付阻碍。

## 从实际图片定位首次超差

我先查看 A 和 Roboto Mono H 两份 PNG，再运行 CLI。A 的左图直接给出外缘（轮廓 0）第一个超差点 p7，分别标出了黑色的“目标 p7”和橙色的“当前 p7”。当前 (315,80)，目标 (315,124)，因此 Y 低 44 个字体单位，X 误差为零。右图标题说明只展示一组最少解；同一轮廓有四组，p0、p5 在各组都必留。只看这张图即可回答初审提出的两道读图题。

以 `python3 -B contour.py examples/aperture.json --svg /tmp/systems28a1v3/review-aperture.svg` 重新生成 SVG，逐字节等于随附文件。再运行 `python3 -B capture_plate.py /tmp/systems28a1v3/review-aperture.svg /tmp/systems28a1v3/review-aperture.png`，Chromium 156 输出 1120 × 748。与随附 PNG 转为 RGB 后逐像素相减，差图为空。

## 生产元组及删点反例

用 `python3 -B production_probe.py --font /tmp/p14-roboto-mono.ttf --export /tmp/systems28a1v3/roboto-h.json` 重新提取已核定 SHA-256 的字体。FreeType 2.13.2 读取未 hint、未缩放的 400 与 700 字重坐标，峰值的 12 点与 fontTools 4.61.1 实例化所得逐点相同，重新导出的 JSON 与随附输入逐字节一致。遍历 4,096 个子集，322 个精确可行，最少需六点。两组最优解分别是全体偶数点与全体奇数点，共同必留点为空，和 H 校样读数吻合。

同一命令重做初审的四点反例。在已有 p0、p1、p3 时最大平方误差 9/4；再删 p1，最大平方误差降到 1，恰好达标。受限最优解为 p0、p3。另运行 `python3 -B -m unittest -v` 和 `python3 -B verify.py`，12 项测试通过，704 个点的独立还原与 11,616 个候选子集的核对均通过。此次生产结果覆盖 H 的一个正向 gvar 元组，校样展示控制点的直线连线；完整字体的字节压缩率和其他字重的栅格效果仍在项目范围之外。
