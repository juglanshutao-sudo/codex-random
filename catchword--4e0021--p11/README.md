# Catchword · 接字审案室

给喜爱档案推理的读者。一本渡口小镇的旧书拆线后，每张对折纸仍保留两片连在一起的书叶。玩家在桌上换序、翻折、查阅正背面，然后选出有依据的证词。项目 P11，独立负责人 /root/catchword，目录 `catchword--4e0021--p11`。

## 立即试玩

在项目目录运行 `python -m http.server 8111 --bind 127.0.0.1`，打开 [本机游戏](http://127.0.0.1:8111/)。游戏为英文原创小说。浏览器无需联网，游戏不加载外部字体或脚本。若浏览器允许，也可直接打开 [index.html](index.html)。浏览器内自动存档按站点保存，Casebook 可导出 JSON 文件并在另一台设备重新打开。

选右侧纸张，按 **Turn sheet** 查看另一面。Outward 和 Inward 调整嵌套深度，Reverse fold 改变前半叶。阅读底部的观察记录和证词，勾选能推翻另一证人说法的一项实物线索与一项文本线索，提交重构。Field guide 随时解释接字、签名和纸叶编号。

![Catchword reading table](evidence/desktop.png)

## 开发前设计与验收

Three original cases from a fictional port printer. Each case starts with shuffled intact bifolia. Folding direction controls which conjugate leaf comes first, and sheet depth determines positions counted inwards from both ends. The four printable faces remain attached. Read surviving signatures, verso catchwords and internal references. Recover one gathering, choose between mutually exclusive witnesses, and cite a physical observation plus a line of literary evidence sufficient to settle their disagreement. An editor's resolution opens only on a supported filing.

Acceptance conditions set before the feasibility probe:

1. Enumerate every allowed depth/orientation combination for each case. Exactly one assembly must fit all observations. Suppressing a named critical observation must admit a concrete rival arrangement.
2. The two citations together must settle the witness across every admissible assembly satisfying them. A single piece of evidence must leave the rival possible for at least one accepted pair per case.
3. Run one complete keyboard-only case, exercise wrong assemblies and insufficient citations, reload a partial case, switch dossiers, and reopen a completed case. Capture and inspect actual desktop and narrow browser views.
4. Let players inspect all four faces and the implied reading order using ordinary buttons. Poor or unavailable local storage must allow continued play.

## Reading room design

| Direction | First action and layout | Small screen and tradeoff |
|---|---|---|
| Reading-room table, selected | Turn a folded sheet on a dark green desk. Inked twin leaves share a crease, with a nesting tray at the side. Large book serif and small monospaced manuscript labels. | Fold stays legible, tray stacks below. Requires a clear distinction between turning a sheet for inspection and reversing its fold. |
| Archival finding aid | Select a row from a narrow typescript catalogue and compare marginal references in an index. | Excellent for short lists but the conjugate connection needs an extra diagram. |
| Evidence wall | Pin passages on a broad gray canvas with colored threads for clues and a side legend. | Linking is visible on desktop but competes with verse on a small viewport. |
| Turning storybook | Turn a full cream spread with a single large chapter heading and narrow marginal notes. | Pleasant linear reading, but switching multiple depths hides important choices. |

Consulted the Wish native design skill and its tactile-paper example on feat/codex-wish-native. The desk gives the paper a functional job. The actual text must stay selectable, controls need a visible keyboard focus, and mobile uses the same objects and rules. [Design skill](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/SKILL.md) · [Tactile-paper example](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/examples/05-tactile-paper-directory-and-cards.md)

## Sources consulted · 2026-12-01

- Folger's catalogue example describes gatherings by leaf counts and notes the difficulty of describing additions and omissions. Our game treats surviving signature marks as partial evidence about positions within a single fictional gathering. [Signature statements in book cataloging](https://www.folger.edu/blogs/collation/signature-statements/)
- VisColl explains how bifolia and singletons form gatherings and distinguishes the ideal formula from a particular copy. Moving a sheet always moves both its leaves here. These small cases model intact bifolia, even where part of the text has been lost. [VisColl collation](https://viscoll.org/collation/)
- TEI P5 §11.3.7 distinguishes catchwords and signatures as evidence of ordering. Our invented printer sometimes prints a catchword on a leaf verso to anticipate the next recto. The cases use damaged marks and repeated opening words without requiring TEI encoding. [TEI manuscript description](https://www.tei-c.org/Vault/P5/4.11.0/doc/tei-p5-doc/en/html/MS.html#mscw)

## Evidence and replay

```sh
node evidence/probe.cjs
node verify.cjs
python tests/browser.py
```

The V0 [feasibility probe](evidence/v0.txt) removed each of three observations in turn. All three together fixed one of 48 assemblies. V1 expands that test to all three authored cases, including a 384-assembly gathering with two identically worded catchwords. Every case has exactly one sufficient citation pair. In the third dossier those citations leave 24 possible bindings and still force the same witness. The complete [enumeration and counterexamples](evidence/assemblies.txt) include each observation's contribution and contain spoilers. Leaf IDs in this report are zero-based, two per sheet in case-data order.

The browser test runs its own loopback server and writes to the evidence directory. Verified with Chromium 156.0.8078.79 and Python Playwright 1.62.0. Node.js 24.22.3 runs the verifier, Python 3.12.14 can serve the UI. Neither is a runtime dependency of the static game itself. [Mobile session](evidence/mobile.png) · [Filed finding](evidence/filed.png) · [Workflow record](evidence/browser.txt)

On initial desktop inspection, uppercase styling made the shelf labels α/β appear as A/B on the pages while the tray used Greek lowercase. I retained the shelf-label case in the page headers, reran the browser workflow and inspected the resulting desktop and 390-pixel touch layouts. The narrow layout keeps the leaves paired and places the nesting controls below them. The independent [V1 playtest and accessibility review](reviews/independent.md) also completed a different dossier at 320px and exported and reopened its finding.

All 40 leaf-side passages, witnesses, endings, case data, source code and generated screenshots are original to this project, released with the [MIT license](LICENSE). Font shapes are supplied by the user's local browser fonts. The optional test driver uses [Playwright (Apache-2.0)](https://github.com/microsoft/playwright-python/blob/main/LICENSE) and a local Chromium installation with its [distributed licenses](https://www.chromium.org/chromium-projects/). No package install is needed to play.

V3 comparison opportunity: when a citation pair permits both witnesses, the interface currently explains the ambiguity. Exposing one actual competing assembly, together with its surviving physical and literary evidence, would let readers examine exactly how the alternative remains possible.

## V2 · 读屏对话框名称

Independent review of the frozen game found that Field guide and Casebook opened unnamed dialogs in Chromium’s accessibility tree. Every dialog now takes its accessible name from its visible heading. The browser test locates the guide by “Working with a gathering” and the casebook by “Your casebook”, including after importing a saved file. The original game only labeled the controls that opened these dialogs.

## V3 · 两种装订，两份证词

Choose one material clue and one textual clue and press **Compare citations**. The comparison counts the bindings consistent with each witness. Expand either account to inspect a concrete order, the positions of the two disputed passages and any uncited observations it contradicts. Ties between possible examples use the order retaining the most leaves at the player's current positions. Closing comparison returns to the original table.

In dossier I the catchword and the Refrain allow four bindings. In one the Charge precedes the Remission; three reverse those passages. The F ii signature and the Refrain also allow four bindings, but all four support Nan. The evidence can settle the dispute before it settles every leaf. The reader can investigate this distinction even before filing a reconstruction.

`python tests/citations.py` independently enumerates all 720, 720 and 40,320 flat leaf permutations. It filters for conjugate positions, tests signatures and actual printed opening words, then counts the compatible witnesses for every material/text pair. [Seven comparison results](evidence/citations.txt) · [Interactive comparison](evidence/comparison.png)

## 独立复验

[首次独立评审](reviews/independent.md) · [最终复验](reviews/final.md)
