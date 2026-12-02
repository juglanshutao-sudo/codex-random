# Port of Masks · 港口面具巡游

三位画者共用一台设备，分别画出面具的脸、衣服和步态。每人只能看到自己这一折，以及上一位留下的两个接缝点。最后展开整张纸，为角色命名，导出 A4 矢量版画。也可独自画完三折，或浏览由晨至暮的三位原创巡游角色。

**开始** · 在本目录执行以下命令，在浏览器打开其输出地址下的 `index.html`。无需构建、账户、外部字体或在线服务。

```sh
python3 -m http.server 8012 --bind 127.0.0.1
```

## At the drawing table

1. Drag on the paper with a pointer, pen or finger. Pick one of three original relief blocks for each fold or use **Blank paper**. Choose an ink and line width. Undo removes the last stroke, block swap or change of seam.
2. Set the outgoing seam to narrow, broad or either lean. The printed block meets these two pins. On blank paper, draw into the short end marks. **Seal & pass** closes the drawing. The next person opens the fold on their own turn. The closed state survives a reload.
3. After the gait is sealed, gather all artists and unfold. Type the title. **Export print SVG** makes a 210 × 297 mm exhibition sheet. **Save drawing file** saves the editable turn or final edition as JSON. **Open drawing file** validates it before replacing the current sheet.
4. For keyboard drawing, Tab to the sheet, move with the arrows, hold Shift for larger steps, and press Space to start and finish each mark. The cursor ring stays on the active fold. Escape cancels an unfinished line. Native controls work with Tab, arrows, Space and Enter.
5. **The procession** opens an independently authored three-part performance. Select a figure and perform its movement score. The full lineup exports on one 297 × 171.84 mm broadside.

The handoff conceals work in the interface. Saved JSON and local browser storage contain the whole edition in clear text. Use one drawing tab per relay. Save a file for long-term storage and before clearing browser data. Undo history for block and seam changes lasts for the current turn. Existing strokes can still be undone after a drawing is reopened. A finished edition reopens in exhibition view.

## The original edition

At 05.10 the tern-headed **Dawn Crier** rings the harbour awake. At 12.40 **The Net Mender** counts openings in a mesh hung from a crab mask. At 20.15 **The Last Lamplighter** carries a glass chest onto a skiff. Each has its own silhouette, movement score, cut marks and gait. Nine hand-authored vector blocks provide 27 head–coat–gait combinations, with three ink colours and freehand drawing over any fold. All shapes, scores, interface code and samples are original to this project. No museum image or external asset is bundled.

[View the original broadside](evidence/procession.svg) · [Workshop screen](evidence/desktop.png) · [Phone screen](evidence/small.png) · [Handoff](evidence/handoff.png) · [Keyboard stroke](evidence/keyboard.png)

## Verification

Run from the project directory. The browser suite uses an ephemeral local HTTP port and a temporary profile. Its default output directory is temporary; pass `--record` only to replace the evidence images and sample exports.

```sh
node tests/probe.cjs
node tests/model.cjs
python3 tests/browser.py
```

| Check | Retained result |
|---|---|
| Sealing, projection and reopen | [V0 probe](evidence/v0.txt) |
| Every pair of seam choices, malformed editions, XML escaping | [Model log](evidence/model.txt) |
| Desktop and touch-viewport relays, invalid import, save and reopen, keyboard-only completion and independent SVG rasterization | [Browser log](evidence/browser.txt) |
| Original three-player sample drawn during the check; its long diagonal is the edge-clipping fixture | [Drawing JSON](evidence/relay.json) · [SVG](evidence/relay.svg) · [Inkscape render](evidence/relay-render.png) |
| Permanent procession shown in two layouts | [Desktop](evidence/desktop-procession.png) · [Phone](evidence/small-procession.png) |

The application uses native SVG, localStorage, Blob downloads and pointer events. Verified with Chromium 156.0.8078.79 (Chromium BSD-style licenses), Node.js 24.22.3 (MIT), Python 3.12.14 (PSF), Playwright 1.62.0 (Apache-2.0), Pillow 13.0.0 (MIT-CMU) and Inkscape 1.4 (GPL-2.0-or-later). These tools are provided by the environment and are not included in the work. System serif/sans/monospace fallbacks supply typography. [Chromium licensing](https://chromium.googlesource.com/chromium/src/+/main/LICENSE) · [Playwright](https://github.com/microsoft/playwright-python/blob/main/LICENSE) · [Pillow](https://github.com/python-pillow/Pillow/blob/main/LICENSE) · [Inkscape](https://inkscape.org/about/license/)

## Development record

- **V0** tested whether one tiny public projection could drive the handoff. The first restore check treated future blank folds as already complete and rejected a valid closed edition. Restricting the completed-fold predicate to earlier panels and the closed current panel fixed the counterexample. The retained probe prints the exact closed and subsequent public projections.
- **V1** added nine vector blocks, two-sided seams, per-panel strokes, keyboard drawing, error handling, local recovery, portable JSON, a single-print reveal and the scripted procession broadside. The original gallery and both workshop viewports were inspected in Chromium. Narrow screens switch the gallery to three selectable illustrated rows and place the live strip above its tools. Long print names were checked and fitted after inspecting the proof.
- The initial scope and the four considered directions are in the [charter](charter.md). The Wish-native [design guidance](https://github.com/juglanshutao-sudo/codex-designer/tree/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3) informed this project through a source read. Digital sheet and seam continuity are tested. Paper stock, printer margins, physical folding, tactile pen hardware and a workshop with human artists remain unevaluated.

### V2 · independent feedback

An outside reviewer typed “Salt Ribbon” and reloaded the revealed edition before the name field lost focus. V1 recovered the old title. The proof and autosave now follow committed input immediately, including composition-end events. An empty draft uses “Harbour visitor” on the proof; typing a multiword name preserves interior spaces. The two pin positions now have outlined direction marks against dark ink and bare paper. The desktop and phone browser relays include the exact rename-and-reload reproduction.
