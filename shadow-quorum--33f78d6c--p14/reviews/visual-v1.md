# P14 Shadow Quorum — blind screenshot review

I inspected the following full captures before accessing any project documents, code, or acceptance criteria. The task supplied was to choose sight-line placements, understand territory scoring and finish or replay a match.

| Capture | SHA-256 |
| --- | --- |
| evidence/desktop.png | 7a276c7b598f83f903b62c7f83217b8941489918df4cdec0376ffca1de3e2b26 |
| evidence/mobile.png, first inspection | Original PNG digest unavailable. The author replaced the in-place file before the first digest was sampled. |
| evidence/mobile.png, pre-freeze replacement | 3a01405502f96824a026f2f6424e60ebd443ff6a2d7c9460705f6937e2cb9635 |
| evidence/ending.png | 94698921cb3055b8e905b2528ca910f68c84b43d7217473d074a1391fe2dea6c |

**Desktop.** Board coordinates, triangle/circle pieces and red solid versus teal dashed sight lines distinguish sides. The preview button names the exact E1 coordinate, and the sentence gives projected totals alongside the 16/16 current tally. Per-region rows make the scoring inspectable. “显示视线” appears while lines are drawn. The small dot suggests state, but the wording could mean the next action will show lines currently hidden. Users need an explicit on/off or hide/show label.

**Mobile.** Full board and “落子 E1” fit together in the capture. The two sides remain distinguishable by shape. The highlighted E1 cell and triangle are washed in teal in this frame even though the turn indicator specifies red. The dark text and clear board edge contrast well; the fine coordinate labels and rays require closer inspection. The preview sentence gives projected scores. The current-score table begins below the captured fold.

**Ending.** “双方和棋”, twelve filled move marks, 12/12 moves and a 12–12 score tell a coherent story. The per-region table and previous-move arrow support review. A new game is available at the top. The active-game English eyebrow “TO MOVE” persists above the ended match and dilutes the final status. The history control presents a move and arrows, which supports stepping through positions; a fresh visitor cannot tell from the screenshot alone how history and game reset interact.

**Closure target.** Give the preview and keyboard/tap focus independent visual identities, and keep the red triangle distinguishable under selection on phones. Make sight-line visibility explicit in both states. Use a finished-state label on the ending card; retain the region tally and history access. No blocking overlap or missing confirmation control is visible.

**Frozen capture recheck.** In the replacement mobile capture at commit 926afed9019e0767796dc329b6613a8b896bb464, the tapped E1 square has a gold border and a peach triangle and corresponds to the red seat shown underneath. The mobile selection-color finding is closed before freeze. The original tap-highlight capture was displayed during the first inspection but overwritten before hashing.
