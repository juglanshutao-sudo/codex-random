# Independent interaction and campaign review

Reviewer /root/winding, 2026-12-01 UTC. Project prefix-post--4e0021--p09, revision 93edb0227668d52384546c749cf17d6aac8d4e02, extracted to /tmp/p09-independent-NfeFS2. I did not implement this project. The supplied goal was to choose dispatches and prefix-free addresses across three offices, then replay a campaign.

## Blind observations recorded before reading author documents or code

I opened evidence/desktop.png, mobile.png, desktop-replay.png and mobile-replay.png in that order. The desktop opening makes the destination, competing score, available jobs, selected address, live fee calculation and dispatch action identifiable. The selected address 0 becomes 00 for delivery under Branch & hold, while 01 is held. That transition is legible in the preview but the tree still marks 0 simply as open, so the prospective fork takes some interpretation. The small diagram labels in the opening mobile capture are harder to read than the dispatch controls. The controls arrive first in the mobile layout, and the tree and ledger are farther down. The replay images show a selectable office, a slider at 4/12, the assignment and a score. They expose both players' ownership and held terminals. Both replay layouts look contained in the screen, though the narrow view's small terminal labels merit a keyboard/zoom check. First-turn and completed-office screenshots alone cannot demonstrate whether replay really reconstructs earlier offices or how legal/imported turns are validated. I proceeded to test those paths.

## Executed tests and source checks

Linux x86-64, Python 3.12.14, Playwright 1.62.0 and Chromium 156.0.8078.79. Each browser run used a distinct loopback port. Chrome's local-file navigation policy blocked the first custom run, so I used an ephemeral loopback HTTP origin. I used a second extraction copy for the author's browser test because it writes screenshots to evidence.

```sh
git -C /workspace/heliograph archive 93edb0227668d52384546c749cf17d6aac8d4e02:prefix-post--4e0021--p09 | tar -x -C /tmp/p09-independent-NfeFS2
cd /tmp/p09-independent-NfeFS2
python tests/spike.py
node tests/model.cjs
cp -a /tmp/p09-independent-NfeFS2/. /tmp/p09-run-Q32ECP
cd /tmp/p09-run-Q32ECP
python tests/browser.py
python -u /tmp/p09-independent-NfeFS2/check_ui.py
```

The spike reproduced 36 toy positions. The model test reported 36 campaigns, 816 positions and 11 heuristic disagreements. The shipped Chromium run completed three offices in ten human turns on both 1280×900 desktop and 390×844 mobile, then exported and reopened an edition. All four regenerated screenshots exactly matched the archived pixels using RGB ImageChops.difference. I inspected engine.js, desk.js, HTML, CSS, both test suites, the seed/action/transcript format and the README. The HTML references only local game scripts and stylesheet. Diagrams are generated from live state. The Field Guide's worked tree (one branch per bit, code at a leaf) agrees with the terminology; the game's scoring and branch reservation are its own design. [Computer Science Field Guide](https://www.csfieldguide.org.nz/en/chapters/coding-compression/huffman-coding/)

My separate browser checks ran at 1280×900, 390×844 and 320×640. At each width I chose order 3 with Enter, selected terminal 110 with Space, chose Branch & hold, and dispatched by keyboard. The ledger showed 6 postage on 1100 and a hold on 1101. Mara sent order 1 on 0 for 23. Undo restored the opening. A pointer click on the wrong-district node rectangle raised the district message.

I imported a one-shift truncated sample; the game completed its rival reply. An import with legs [[],[]] reported an unfinished prior office and preserved the previous ledger. A three-office all-pass transcript (10,12,14 passes) opened as a 0–0 drawn tour, with the first replay ending at 10/10 and 0–0. For the supplied complete sample I selected each replay office and pressed End on the range input. Results were 6/6 at 48–44, 6/6 at 36–48, and 12/12 at 77–71. The final campaign displayed 161–163. Export and JSON reopening preserved the entire sample's three action lists. No uncaught page exceptions occurred in the final checks.

## Findings and disposition

1. **Medium, responsive overflow on valid seeds.** Start a new edition with 64 uppercase W characters. At 390px viewport width, documentElement.scrollWidth became 487px. At 320px it was also 487px. The archive prints the full seed as one unbreakable word. Wrap it anywhere or use another accessible line-break strategy. Add this case to the narrow-screen geometry checks.
2. **Medium, focus order disagrees with the narrow reading order.** On a fresh mobile page press Tab from Rules & scoring. Focus advances through four tree nodes and the schedule before the first mail card. At 390px the browser jumps from scrollY 0 to 453, then back to 0. At 320px it jumps to 636, then back to 72. CSS moves the dispatch panel before the tree visually but retains the desktop DOM order. Align keyboard and visual reading order while retaining desktop layout and the native route selector. Test sequential Tab presses starting at the top of the page on both breakpoints.
3. **Low, incomplete SVG button hit area.** On desktop after choosing an East dispatch, the center of the bounding box of the group for route 0 falls in the unpainted gap between the address and its status. Playwright's ordinary button click at that point timed out with the root SVG intercepting pointer events. Clicking the painted rectangle immediately delivered the expected district message. Give the group a continuous hit surface with the visual extent of its label and status, and test the group's center on desktop and touch widths.

The campaign, score reconstruction and transcript replay are reproducible unchanged. Request targeted corrections and fresh verification on the three interaction issues. This review used automated browser input; subjective game balance and play by people using assistive technology remain unmeasured.
