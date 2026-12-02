# P12 · Mirror Folio · Independent visual and operational review

## Blind screenshot observations

I inspected evidence/desktop.png and evidence/mobile.png before reading project code, documentation or author notes. A staged print and coordinated ink choices establish a printmaking tool quickly. The controls imply I can select a reflecting polygon, change launch and contact count, replay a path and download an SVG. The desktop arrangement puts angles and settings alongside art. The phone retains the whole composition before its controls, with clearly separated touch rows. The shape control has both icons and text. In the print the hairlines and technical marginalia are far less prominent than the wider golden and coral bands; lettering and registration marks become extremely small in the phone image. The boundary and successive bounces are difficult to distinguish at full density. I would try a shorter trace to see how it was produced, and inspect the actual exported print and seed round-trip.

## Independent implementation and live operation

Task P12, reviewer visualqa. I did not author the work. I reviewed an isolated archive of 28011bc571018af2eca48047ea3544555677c2b5, tree ac196c92a6cb05dca43feb872e7817519f289be0. Linux Chromium 156.0.8078.79, Node 24.22.3 and Python 3.12.14/ElementTree were used. Actual Chromium operated the desktop 1440 × 900 and touch-emulated 390 × 844 interfaces on loopback HTTP.

- `node tests/engine.mjs` passed 19,440 reflections with largest reported reflection residual 3.28e−14 and contact-on-edge residual 6.50e−16. The checks include a 1,000-return analytic square orbit, vertex and grazing cases. `python tests/browser.py` passed desktop keyboard sliders, note dismissal, changing geometry/ink, playback stopping for 420 ms at contact 3, and SVG/JSON round trips. The mobile view retained an accessible shape name and direct touch targets. Chromium reported zero page errors.
- In a separate session, I chose Cut square and Juniper, entered seed 4294967295, set depth to its maximum 96, then used keyboard Home and two ArrowRight presses on the timeline. I downloaded both outputs. A standalone XML parser found nine polylines, each with three points for the origin and the two visible contacts, plus the matching recipe with angle 31, depth 96 and steps 2. After changing the shape to Triangle, opening either file recreated the prior preview byte-for-byte in the DOM. This validates the output of a partial, high-depth work rather than only the supplied example.
- `engine.mjs` computes a first positive ray/edge intersection and reflects the direction in the edge tangent; `plate.mjs` renders recorded hit points, same-edge strips and a central-ray register. Relative to the cited Weigand/Seyboldt material, the deployed controls expose a deterministic family of ordinary polygonal reflection traces. The contact-by-contact scrub and ink choices make it possible to select a composition, consistent with the cited process-art approach. Downstream plotter/physical print and browser engines other than Chromium were not tested.

## Findings and disposition at 28011bc

**Medium · P12 owner · invalid seed and a successful export can coexist.** At seed 4294967295, enter 4294967296 and press Enter. The field remains invalid with the error “Enter a whole number from 0 to 4294967295.” Click Save settings. It downloads the previous seed 4294967295 and announces “Settings saved at contact 2” while the field still displays 4294967296. SVG uses the same unchecked model and button path. Have both export actions require a valid seed or explicitly restore/identify the effective seed before saving; a recipe is essential for reproducing the displayed work.

**Medium · P12 owner · array-valued imported geometry or ink bypasses type validation.** In a valid settings JSON, replace the string geometry with `["triangle"]` and reopen. Chromium reports “Print reopened at contact 2” and renders the triangle, yet none of the three boundary buttons is selected. `Object.hasOwn` coerces the array to a key, whereas the buttons compare a string to the stored array with strict equality. Validate that geometry and ink are strings before membership checks and preserve the current work on rejection.

The paper, surrounding controls and actual SVG agree. The frame slider gives a substantially different visual result at low and high contact counts and offers a way to observe the reflection mechanism at a mobile scale. Generation, playback and well-formed round trips passed. Validation and export-state consistency require correction.

## V3 独立复验 · fee6a29c42d4bafedbada4707c2458e4f5484051

复验者 visualqa。git archive 临时副本，产品子树 dcbe557443e5d2dc67227b1e2eb511c8b7910ece。Linux Chromium 156.0.8078.79、Python 3.12.14/ElementTree、Node 24.22.3；1440×900 桌面及 390×844 模拟触屏实际操作。

1. `node tests/engine.mjs`、`node tests/inspection.mjs`、`python tests/browser.py`、`python tests/review.py`、`python tests/editions.py` 全部退出 0。非法 seed 禁止 SVG 及 JSON 下载，切换几何仍保留错误草稿。包括数组类型 geometry / ink 在内共 11 个不合规格请求被拒绝并保留原作品，改正后正常保存 seed 7。角度 179° 配对得到 174° 工作副本；双叶 SVG 1492×556，在浏览器独立打开时每张宽 720，18 条轨迹分居两侧，双联 SVG 和 JSON 都能还原 A/B。
2. 独立用手机制作未被现有样例覆盖的极端组合：先将默认六边形移至零次接触再配对。在工作叶设切边方形、seed 123、深度 24 并移至帧末，交换 A/B，下载 SVG。XML 中左叶为切边方形、36°、seed 123、24/24，有 9 条轨迹；右叶是六边形、31°、seed 2718、0/24，有 0 条。先返回单幅再打开此 SVG，恢复成双幅，工作画面仍为 0/24。把 seed 改成 4294967296，保存和交换均禁用，显示错误信息。探针退出 0。
3. 操作后查看 desktop-v3.png 和 mobile-v3.png。在桌面相邻两幅上可直接比较固定种子仅旋转 5° 引起的折线路径变化，手机上下堆叠并保留 A/B 和角度。打开 Inspect contact 的工作叶明显降低背景束线亮度并突出当前接触的线和端点，文字标出边号与容差；不应据此声称全局周期。未进行纸张实印、跨浏览器及物理设备验证。

**V3 结论：旧导出与输入验证问题关闭。双联、交换、单/双幅回开、轨迹检查和独立成品验证通过。**
