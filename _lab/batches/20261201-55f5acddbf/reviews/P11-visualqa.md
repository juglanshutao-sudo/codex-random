# P11 · Flip Register · Independent visual and operational review

## Blind screenshot observations

I inspected evidence/v1-desktop.png and evidence/v1-mobile.png before reading project code, documentation or author notes. The recognizable moth, six distinctly shaped thumbnails and per-frame timings make the drawing/animation loop clear. I would choose an ink, edit a frame on the checkerboard, play it and export an atlas. The checkerboard itself is easily distinguished from the dotted work surface. The active pencil, selected ink and active frame have multiple visual cues. On mobile the editor, tools and exposure are all visible, though only two full thumbnails and a sliver of the third fit beside playback. Further frames appear to require horizontal scrolling. The small footer links that start a blank clip and the coordinate/instruction text are much less prominent than saving/exporting. I would check if the selected mark and playback can be operated by keyboard.

## Independent implementation and live operation

Task P11, reviewer visualqa. I had no implementation or design role. The baseline was an isolated git archive of 28011bc571018af2eca48047ea3544555677c2b5, project tree 98f8ac492d41be0f2d2e03f231db221e2e0bbc25. Linux Chromium 156.0.8078.79, Python 3.12.14/Pillow/zipfile and Node 24.22.3 were used. Desktop 1440 × 900 and touch-emulated 390 × 844 runs were served over loopback HTTP.

- `node tests/spike.cjs` and `python tests/browser.py` passed. The latter drove real Chromium drawing, interpolation, erasing, onion skin, copying, exact exposure and sample reload. Its third-party decoder matched all 8,960 indexed pixels in a 280 × 32 atlas. The simulated browser clock reached, held and left the 373 ms blank frame, with the seventh frame's end at 1,073 ms.
- In a separate touch-browser session I started a blank clip, drew one pixel by keyboard, duplicated it, added another pixel, inserted a transparent third frame, and set its duration to 4,999 ms. After Load sample, Escape dismissed the discard dialog. I used the UI to save the project and download the ZIP. Independent Pillow and zipfile extraction returned a 120 × 32 palette PNG with transparent index 0. Each 40 × 32 slice matched all 1,280 saved indices. The three nonzero pixel counts were 1, 2, 0. JSON starts were [0, 120, 240], holds were [120, 120, 4999] and total was 5,239 ms. Opening an invalid {} file reported the required format and retained the three frames. The shipped edited project and atlas are accessible in examples/.
- The export resolves the motivating empty-frame and mixed-duration handoff described in the README's Aseprite discussions. Unlike a single FPS, its half-open interval map preserves the intentional long pause in the exported sheet. I compared `model.js`'s frame rectangles and pixel validation with `codec.js`'s indexed PNG rows and zipped JSON, then decoded a real download with a separate implementation. The editor is intentionally bounded to one 40 × 32 track with 1–32 frames. I did not test a downstream game engine, physical touch device or native screen reader.

## Findings and disposition at 28011bc

**Medium · P11 owner · custom palette labels describe different colors.** Save a valid project, change the second palette entry (index 1) to `#00ff00`, reopen the file, and tap the first swatch. The green swatch and hex display are accurate but the selected label reads “Midnight” and the accessibility name says “Midnight ink.” The importer accepts custom RGB values and preserves them. `studio.js` always derives text from the stock array in `model.js`. Use names for matching stock colors and a truthful index/hex label for other colors; apply the same logic to the swatch, selected ink and keyboard cell announcement. The replace dialog's accessible name is also empty in Chromium despite its visible heading.

The changing silhouettes provide a concrete reason to play and edit the sample. The mobile strip permits horizontal navigation, and the same piece can be edited, replayed, transferred and verified at pixel level. Core drawing, playback and deliverables passed. Custom palette accessibility needs a repair.

## V3 独立复验 · fee6a29c42d4bafedbada4707c2458e4f5484051

复验者 visualqa。git archive 临时副本，产品子树 70428203c4cde1a78ba4e717e3c2119af44f6155。Linux Chromium 156.0.8078.79，Python 3.12.14/Pillow/zipfile，Node 24.22.3，使用桌面 1440×900 和触屏模拟 390×844。

1. `node tests/spike.cjs`、`python tests/browser.py`、`python tests/review.py`、`python tests/workflow.py` 均退出 0。旧的 #00ff00 文件在 swatch tooltip 和可访问名称中正确报告 Ink 编号与十六进制；选中标签、键盘格子陈述、调色板中移动过的原厂色名和 Replace this clip? 的可访问名称均正确。改色样例涉及 1,119 个着色格，又逐一验证了全部 8,960 个图集索引和 7 个帧时长。一次多采样拖画只需一次撤销，40 步历史边界、改写分支后的重做、回到保存态和脏稿离开均通过。
2. 独立新样本：手机另起空白片、用第 2 色绘一个格子、复制该帧，将此色改为 #019AF1。界面准确提示 “2 cells use this ink across 2 frames.”，swatch 名为 “Ink 02 · #019AF1”。触屏撤销恢复 #633D59，键盘 Ctrl+Shift+Z 再改为新色。Pillow 解开实际下载 ZIP 的 80×32 PNG，两个来源矩形原点都为 RGBA (1,154,241,255)，总时长 240 ms。再次撤销，改当前帧为 20 ms 后，旧分支重做被禁用。该探针退出 0。
3. 操作后查看 v3-desktop.png 和 v3-mobile.png。改色后的飞蛾和七格帧条能直接辨认，新色选中状态有标记、名称与色值，透明第 4 帧保留其 373 ms 标识。手机底部只显示部分帧条，横向滚动可选余帧。未实测手机 Safari、外部引擎接入或真人读屏。

**V3 结论：原颜色误报与对话框问题关闭。改色、撤销/重做、历史分支和导出的像素/时长一致性通过。**
