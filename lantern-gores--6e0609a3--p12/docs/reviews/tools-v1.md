# P12 Lantern Gores 第一轮独立审查

版本 V1，提交 `fdebc268643e2a597c1fe389745dc9847a5a50c0`。签署人：独立审查代理 /root/review_tools，2026-12-01 UTC。在冻结提交的 git archive 上生成与目检，没有进行实物打印。

**需求与实物。** CCNY Planetarium 的制作者记述了打印多瓣、贴合曲面的实践困难。核查项目的排页、重叠、十字配准算法及 cover/tiles 的印版实现。多页模板的裁边说明直接影响使用者能否保全轮廓。[CCNY 教育者记录](https://ccnyplanetarium.org/posts/2021/04/16/Globe-Drawings-for-Earth-Day.html)

**用户操作与视觉检查。** 用 `python3 -B lantern.py --out default-pattern` 生成 A4 版，并用 `python3 -B lantern.py --diameter 360 --gores 4 --tab 7 --paper Letter --margin 12 --overlap 14 --out letter-pattern` 制一张 2×3 跨页纸样。两份新 PDF 用 PyMuPDF 逐页栅格化，再实际打开 3 页及 7 页的图像校样。可辨封面工序、编号、深色外形、橙色胶舌根、绿色刻线和页脚标尺。回读 Letter PDF 的七条标尺均在 50.00000–50.00001 mm。verify.py 重建了 1,308 个外形点、203 个印刷探测点和 28 个配准探测点。原项目 4 项测试通过。

**P1，二维拼页说明会让纸边遮住剪裁线。** 从真实 Letter PDF 提取的原文为 “Trim the incoming sheet along its top or left frame.” 依编号铺到 R3C2 时，同时有上方和左侧邻页。只剪上框，余下 12 mm 左纸边会覆盖已铺页的 17 个轮廓点，范围从 (127.869,547.708) 到 (139.136,562.093) mm。只剪左框，保留的 26 mm 页头会覆盖上方邻页的 33 个轮廓点；R2C2 的同类错误也会遮住 31 点。数字来自重新打开的 layout.json 的页窗与 master.svg 切线顶点相交计算。印版目前只写页号与打印比例，无法补足封面的歧义。

**闭环标准。** PDF 和 README 说明铺页顺序及双向裁边。行号大于 1 裁上框，列号大于 1 裁左框，同时满足时两边均裁。逐页 SVG 和 PDF 应给出易辨的相应边提示。按上述 2×3 样例重开检查页号、操作文字和比例。实体粘接仍未验证。

补充数字铺页实测。把实际 PDF 以 4 像素/mm 栅格化，按编号逐张裁剪、平移、覆盖，再对整瓣 SVG 的 1,308 个切线点探测深色印迹。二维交叉页均裁上、左时保留 1,308/1,308 点；只裁上边保留 1,292 点，16 点丢失；只裁左边保留 1,246 点，62 点丢失。探测窗半径为 2 像素，邻近未被遮盖的线条可落入该窗口，所以像素丢失计数略小于几何相交计数。
