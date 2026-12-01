# Wish design guidance for Heliograph

Examined the GitHub contents of `juglanshutao-sudo/codex-designer` on the requested `feat/codex-wish-native` branch on 2026-12-01. The branch resolved to [8485e3bc873d5c6395afc0cfbcbae52560ca8ce3](https://github.com/juglanshutao-sudo/codex-designer/commit/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3). This was a source read through the GitHub connector. No install or script run.

| File inspected | Git blob |
|---|---|
| [SKILL.md](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/SKILL.md) | 2ea30c9965b3f64e33e11683d5c4ca36e8520ccc |
| [prompts/wish-mode-full.zh-CN.md](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/prompts/wish-mode-full.zh-CN.md) | 660c6f940f7e3610ed34b1e29a77055e4a696275 |
| [references/wish-toolkit.md](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/references/wish-toolkit.md) | 37e82bf8bdadd4fad4fc1635a077bc0beb89c198 |
| [references/design-methodology.md](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/references/design-methodology.md) | 3aa623982a75aa65e173261e8a7b5490f572781b |
| [references/craft-patterns.md](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/references/craft-patterns.md) | 62055d9367629c06199e02840043d66efdd818bf |
| [examples/README.md](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/examples/README.md) | 009ba43691a1ced3109568f47e22ea2bc84540c3 |
| [references/delivery.md](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/references/delivery.md) | e05c94c8ec8b6869f852ba0e6ddf9c14ce06983b |
| [examples/05-tactile-paper-directory-and-cards.md](https://github.com/juglanshutao-sudo/codex-designer/blob/8485e3bc873d5c6395afc0cfbcbae52560ca8ce3/examples/05-tactile-paper-directory-and-cards.md) | 2ac944f67b87e200f4445f601bd103a624e5d43f |

## Guide for project owners

Choose four different structures for a new GUI. Compare the first action, geometry, typography, material, focus, mobile treatment and cost. Pick one that puts a live decision on the first screen. Use real action labels, clear state, visible keyboard focus, touch-friendly targets, and stable reduced-motion feedback. Choose a natural CLI or media artifact for work whose central operation is file processing. Test independently for function, appearance and saving. Actual operation and screenshots must cover desktop and a narrow viewport for GUI works. A fresh reviewer sees screenshots and the user's goal before being told implementation intent. Record specific defects, repairs and rechecks, or identify the visual review as outstanding. The Wish two-round visual refinement budget concerns styling. Apply the batch's separate functional iteration and reviewer rules.

| Work | Four structures considered | Selected treatment and first action |
|---|---|---|
| Prefix Post | Branching postal route map, shift ledger, telegraph workbench, two-column tournament sheet | Branches occupy most of the view. Use an ink-black tree on ivory with distinct unassigned/assigned/expandable shapes. Click an active order then a leaf to see weighted bit cost and what capacity remains. On a phone use an equivalent depth-grouped leaf list. |
| Margin Choir | Waveform workstation, cue ledger, split-screen cinema projection, notebook script | A keyboard-first offline cue file and render command fit the file-to-media work. An optional generated proof shows source vs extended output time side by side. Review the exported film itself at its intended frame and listen to it. |
| Catchword | Reading room table, archival finding aid, chronological evidence wall, page-turning storybook | Orient one bifolium on a reading room table. Recto, verso and conjugate leaves stay visibly paired. Evidence can be read as normal text; tap and arrow controls cover actions that otherwise look draggable. |
| Port of Masks | Pass-and-fold cabinet, artist's desktop, parade poster wall, live shared drawing board | Choose a line and draw on one fold. A quiet paper stage exposes only the live band and two seam hints, followed by a private handoff and then an upright exhibition print. Use visible stage labels and an opaque pass screen on shared devices. |

The paper directory example suggests strict ink/paper separation and legible actions. Its card layout and static metrics do not express these projects' core actions. Use fonts available in the actual runtime and include system CJK fallbacks where applicable.
