# P09 · Quarterfall · Independent visual and operational review

## Blind screenshot observations

I inspected evidence/desktop.png and evidence/mobile.png before reading project code, documentation or author notes. The arranged pieces and frame read as a physical Connect Four game. The coral ring and yellow cross remain distinct without color, and the compass explicitly explains a shift from the current direction to the one after a drop. On desktop I would click the highlighted column, expecting my disc to rise to the dotted hole and then the board to settle right. The number labels are small, and the right-edge numbers in the mobile state are difficult to read against the dark frame. On mobile the board appears before the text explaining where to enter. The desktop state says the opponent is CPU while the phone screenshot presents P1/P2, so I would check both modes. The small square following Review looks like a missing icon on both screenshots.

## Independent implementation and live operation

Task P09, reviewer visualqa. I did not design or implement this project. I reviewed an isolated git archive of 28011bc571018af2eca48047ea3544555677c2b5, project tree 685b3cf1302927c3be89eb713a088b589eaa2d55, on Linux with Chromium 156.0.8078.79, Python 3.12.14 and Node 24.22.3. The screenshots were inspected first. The live checks used loopback HTTP and actual Chromium input, including a 390 × 844 emulated touch viewport and a 1440 × 900 desktop viewport.

- I ran `node tests/spike.mjs`, `node tests/engine.mjs` and `python tests/browser.py` in the isolated copy. These passed, including nine actual touch moves, a saved/reopened 15-move game, rewinding, challenging a position and four highlighted winning counters. The two-player settings, Club opponent, textual board and replay shelf are implemented. The current player, current/next direction, and four-move history support deciding the next move. The CPU turn and end result were distinguishable from live interaction.
- I independently tested the advertised keyboard route and the replay errors. In the replay shelf, `QF1-212212212212211` produced “That lane is full or outside the board.” Appending `1` to the valid terminal code produced “The match is complete.” Importing `QF1-363126333313633`, going back one move, choosing Challenge and tapping lane 3 won after rotation. The displayed final right edge, read from top to bottom, was E, E, E, E, O, O. The game highlighted the first four cells. This shareable string is its durable inter-device output.
- I implemented a separate Python oracle that moves individual counters one cell at a time until no move remained. The four-in-a-row scanner explicitly enumerated four directions. With random seed 2147, 320 complete games supplied 4,046 intermediate or terminal positions. All matched the JS engine on token IDs/placement, gravity and terminal outcome. The terminal mix was 82 immediate lines, 229 single-color lines after tilt and 9 simultaneous-line draws. This sample did not produce a full-board draw. Source comparison with `engine.mjs` showed that the production engine compacts ordered tokens along precomputed lanes and checks fixed four-cell windows, so the independent oracle exercised a different calculation.
- The game intentionally differs from the README's fixed-gravity Connect Four solver and Pentago references. The computed next position follows the fixed down–left–up–right sequence; there is no post-drop choice of direction. Hover focus previews a landing and the textual board identifies both colors. I did not test an actual phone, screen reader or the AI's optimality.

## Findings and disposition at 28011bc

**Medium · P09 owner · lane shortcuts stop after using ordinary controls.** Start a local New match; the dialog closes with focus on `#setup`. Press 3. The result stays at TURN 01. Focus the third lane and press Enter; TURN 02 appears. Open Rules and dismiss with Escape; focus returns to Rules. Press 4; TURN 02 persists. The global listener excludes all focused buttons except lanes, though the rules and README advertise 1–6. A lane activated with Enter is removed in the next render, leaving BODY with focus. Allow digit shortcuts on ordinary unfocused-input controls and return keyboard focus to a valid lane when appropriate. The Rules dialog also has an empty accessible name in Chromium's accessibility snapshot (“dialog”), even though a visible heading is present. Bind its dynamic title to the native dialog.

Aesthetic/engagement judgment: the drilled board, two redundant disc symbols and forecast compass make repeated play easy to follow. The lane numbers could be easier to read on the phone; the screenshot's small Review arrow is cosmetic and its button remained usable. The engine, replay and CPU workflows passed. Keyboard behavior needs correction before claiming an unobstructed keyboard route.

## V3 独立复验 · 1c661cd0651b110e8402ecc27e0525726c007726

复验者 visualqa。本轮直接从上述提交执行 git archive，产品子树 c4ed5fe4030369bda22bc71f34c48600d03f8d8e。Linux Chromium 156.0.8078.79，Python 3.12.14，Node 24.22.3。由本机 HTTP 提供临时副本，实际操作 1440×900 桌面和 390×844 模拟触屏。

1. 退出情况：`node tests/spike.mjs`、`node tests/engine.mjs`、`node tests/study.mjs`、`python tests/keyboard.py`、`python tests/browser.py` 均退出 0。测试重现了 New match、Rules 关闭后的数字键，操作后的通道焦点和对话框名称，旧报问题已关闭。CPU 完赛、手机九步、导入、回退和重开挑战全部通过。
2. 独立手算并从空的双人棋局实测：在 Move study 选 6，显示 “Ember lands at F6.”，右侧显示 “1 disc shifts · new disc at A6.”。提交后实际棋谱仅含第六通道，轮次为 02。打开 Rules 再 Escape，直接按 2，进到 03。两张图都提供从顶行开始的六行棋子文字。官方情形另涵盖直接成线跳过旋转、自己落子使对手获胜、落子未成线但旋转后获胜、同次旋转中八枚棋子构成双方同时成线。只预览不会改写实际棋谱。脚本退出 0。
3. 操作后查看了固定提交的 move-study.png、mobile-study.png。桌面两张棋盘能分清新增棋子和最终成线，手机同时保留两阶段、平局原因与实际开局按钮。手机棋子较小，编号、坐标说明和独立落子按钮提供替代读法。未使用真实手机或辅助读屏软件，也未验证电脑必胜性。

**V3 结论：原键盘/对话框缺陷关闭，两阶段预演、落子执行和回放通过。**
