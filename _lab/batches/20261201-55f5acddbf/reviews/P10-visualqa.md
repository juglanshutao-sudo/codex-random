# P10 · KerfNest · Independent visual and operational review

## Blind screenshot observations

I opened the desktop, mobile and assembly PNGs before reading code, project documentation or author notes. The six jagged silhouettes on the technical grid make the output immediately recognizable as flat cut parts. Orange and the inspector identify one selected part. Millimetres appear beside the dimensions, cut bounds and assembled outside dimensions, which helps distinguish those three quantities. The mobile screenshot moves the settings below the drawing and makes individual part labels too small to read, though the inspector still names the selection. I would change a dimension, choose a face, compare its tabs in the exploded view, and export. The desktop assembly screenshot cuts off the bottom of the exploded box at the fold, so I would check vertical scrolling, the full figure, and whether selection works when faces overlap.

## Independent implementation and live operation

P10, reviewer visualqa. I had no implementation or design role. After recording screenshot observations, I worked from an isolated archive of 57319b3b31ebf45b5b2c2084b7a5451430bc1b5d, project tree 24908e0bea91c35708c94b825342c4b9d2cad2ec. Linux Chromium 156.0.8078.79, Node 24.22.3 and Python 3.12.14 were used on loopback HTTP. Tested 1400 × 900 desktop and 390 × 844 touch emulation.

- Supplied commands `node tests/solid.mjs`, `node tests/sheet.mjs` and `python tests/browser.py` passed. The solid check examined 2,185 cell centers for three cases and found no missing/multiply occupied shell cells. The layout check covered 18 contained panels and 45 nonoverlapping pairs. A download reopened as SVG in Chromium with six closed positive-length paths and physical dimensions 394.45 × 190.3 mm. The phone supported switching views and using the inspector with no document overflow.
- My separate browser run used inside 147 × 69 × 47, thickness 4, kerf 0.24 and 9 segments. The assembly read 155 × 77 × 55 mm. A keyboard-selectable native inspector changed the named selection and the canvas accessible title. A real download parsed with ElementTree produced a 413.72 × 172.48 mm sheet, six named closed contours, 68 vertices per panel and zero zero-length edges. Lids measured 155.24 × 77.24 mm and fronts measured 155.24 × 55.24 mm; outer margins were 5 mm and the three columns had 8 mm inter-panel clearance.
- Invalid kerf equal to thickness disabled export, cleared the inspector bounds and displayed “Unapplied changes.” Reload restored the prior valid parameters. A damaged locally saved design fell back to width 120. I could select Back through the inspector at 390 px and read its 126.15 × 61.15 mm bounds. No uncaught JS errors occurred.
- I compared the occupancy/contour construction in `joints.mjs` with the joined-shell and half-kerf claims in the README, then compared presentation in `app.mjs` to `sheet.mjs` and the actual SVG. Like the cited ClosedBox/MakerCase workflows, changing an inside dimension updates multiple faces and a physical-units output. The fixed six-face layout and lack of machine/stock tuning are accurately documented. No physical panel was cut, assembled or strength-tested.

## Findings and disposition at 57319b3

**Medium · P10 owner · keyboard stepping never reaches legal segment counts.** With default 7, Chromium reports `validity.stepMismatch=true` and `checkValidity()=false`. ArrowUp produces 8, a validation error and disabled Export. A second ArrowUp gives 10. The input has step 2 and its implicit native base is zero, whereas the engine accepts only odd integers 3–51. Give the control an odd step base and its actual bounds, and verify both directions and the endpoints.

**Medium · P10 owner · export rounding collapses valid cut segments.** Use width 7.0007, depth 69, height 47, thickness 4, kerf 1 and 7 segments. The interface enables export because the 1.0001 mm pitch exceeds 1 mm. The generated 136.001 × 174 mm SVG contains 4 adjacent duplicate vertices on each lid/base and 6 on each front/back, for 20 zero-length segments; left/right have zero. The toe width is positive in the mathematical model but rounds away in `sheet.mjs`'s three-decimal coordinate output. Preserve topology at the chosen coordinate precision or explicitly reject dimensions whose contours collapse. This is a digital artifact defect; I make no claim about physical manufacturability of this extreme case.

**Low · P10 owner · checked-in desktop images predate the final drawing bounds.** Running the shipped browser script at the pinned code yields a fully visible exploded model, inspector and footer at 1400 × 900. The archived assembly PNG at the identical viewport crops the model and inspector. The independently captured assembly SHA-256 starts 716f27be vs archived 6050ddbb. Desktop cut PNG also differs; the mobile PNG is byte-identical in both runs (2ca925da). Update the two desktop images from the final implementation. The actual assembly is clear and fully contained.

The drawing and assembly make the output understandable without CAD experience. Changing a parameter visibly affects related panels; a selected face retains its identity across the views, and the exported file has usable units and identifiable pieces. Conventional dimensions and invalid-state recovery passed. The input stepping, output precision and stale desktop evidence should be corrected.

## V3 独立复验 · fee6a29c42d4bafedbada4707c2458e4f5484051

复验者 visualqa。固定提交 git archive 临时副本，产品子树 03e838cd76436f9311bbc0cd6dd71ef596cd7f99。Linux Chromium 156.0.8078.79、Python 3.12.14/zipfile/ElementTree、Node 24.22.3。实际操作 1400×900 及 1440×900 桌面、390×844 模拟触屏。

1. 退出情况：`node tests/solid.mjs`、`node tests/sheet.mjs`、`node tests/precision.mjs`、`node tests/stock.mjs`、`python tests/browser.py /tmp/visualqa-55f5/v3-kerf-images` 全部为 0。奇数步进和两端恢复正常，本人手机键盘从 7 按 ArrowDown 得 5。原先 7.0007 mm 内宽轮廓的 312 个顶点全部保留，最短正边按 float32 读取为 0.0000991821 mm；更细、无法表达的情况被明确拒绝。
2. 独立从触屏下载：默认盒尺寸、5 段，禁转，板尺寸 155×102。zipfile 校验 CRC 通过，ElementTree 读获六个按序号命名的 SVG，lid、base、front、back、left、right 各一次。六份物理尺寸正确；轮廓均无零边，全部位于四边 5 mm 余量以内。把板宽改成 25，下载禁用并提示 Lid 需要的尺寸。另一次 105×165 实测包含五张板，最后一张有两个板件，ZIP 回开正常。
3. 操作后复看固定提交的 assembly.png、stock.png、mobile-stock.png。整幅爆炸图、面板检查器和页脚在桌面清楚呈现。独立重拍桌面、装配和普通移动图与归档图逐像素一致。分板图的页面布局和轮廓一致；桌面下拉控件和手机视图切换按钮的局部焦点状态有像素差异。手机可以直接查阅选定面板和 2/2 页。
4. **新发现，中等，P10 所有者。** 默认内尺寸 120×80×55，厚度 3，切缝 0.24。勾选 Fit to stock，关闭 90° 旋转，输入板宽 136.24、高 96.24 mm。装板失败且禁用导出，但报文要求恰好 136.24×96.24。两数分别改为 136.240001 和 96.240001 就显示六张全装入，可下载。独立 Chromium 边界探针退出 0（成功重现缺陷）。`stock.mjs` 严格比较超界，实际浮点长为 126.24000000000001。Node 对切缝 0.02、0.05、0.21、0.30 亦重现。应在实际浮点误差尺度比较边界，覆盖恰好适配、确实过小和相邻板件恰好满足间距的测试。

**V3 结论：旧三项关闭，通常分板、ZIP 与回开通过。精确适配边界仍需要修复。** 未实切、实装，亦未验证最少板数。

## V4 独立复验 · 0ccb13c2097d0b7d604d3e7c8258545f53a47ecd

复验者 visualqa 从固定 SHA 单独 git archive，产品子树 21f342ba72e3cfcf34cb1f30d77fba706e140079。Linux Chromium 156.0.8078.79、Python 3.12.14/Decimal/ElementTree/zipfile、Node 24.22.3。产品代码未由复验者修改。

1. 执行 `node tests/solid.mjs`、`node tests/sheet.mjs`、`node tests/precision.mjs`、`node tests/stock.mjs`、`node tests/exact-stock.mjs` 和 `python tests/browser.py /tmp/visualqa-55f5/v4/screenshots`，全部退出 0。官方 Chromium 1400×900 桌面和 390×844 触屏覆盖旋转、禁转、选择、持久化恢复及 ZIP 中的 SVG 独立回开。
2. 另写触屏探针，沿同一用户流程对 0.02、0.05、0.21、0.24、0.30 mm 五种 kerf 实际下载 ZIP。默认盒、关闭旋转、板材宽 136+kerf，高 96+kerf。五份均成功且各含六张，每个板件正好出现一次；用十进制定点数重新解析全部下载轮廓，边距均 ≥4.9999999999999 mm。对每种 kerf 分别将宽或高单独减 0.00000001 mm，十个反例全部禁用下载；恢复原尺寸立即可以下载。原 136.24×96.24 mm 的失败已消除。
3. 另设 kerf=0.24，板材 270.48×96.24 mm。实际 ZIP 内共三张，第一张容纳 lid 和 base，两条轮廓外接边相距恰好 8.00 mm。只将板宽降至 270.47999999 mm，重新下载有四张，lid 所在页改配较窄的 left；六件仍各出现一次。这一边界直接来自解析成品。独立探针退出 0。
4. `stock.mjs` 对床面和相邻板件使用随坐标规模调整的机器舍入余量。这些用例覆盖 5 mm 边界和 8 mm 最小间距，未评价物理切割精度、真实材料装配或最少板数。

**V4 结论：V3 的精确适配问题关闭。默认盒在五档切缝下的恰好适配和真实不足可区分，双板精确间距与分板 ZIP 通过。**
