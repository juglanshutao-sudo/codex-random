# Verification history

## V0 · can a move force meaningful handoffs?

The board has twelve integer stations. For clockwise distances a and counterclockwise distances b, relative sweep is a+b. First encounter distance is the forward gap to the opposing hand; when departure angles coincide it is twelve. Generate later encounters at twelve-station intervals and include t=1, exclude t=0. Exchanging before endpoint delivery handles simultaneous arrival. Each item has its own stamp cursor, so a required stop on one card can make otherwise commutative movements order-sensitive.

Executed `node tests/oracle.js` against independent integer substep coincidence detection over 14,400 start/velocity combinations. It includes 1,440 double encounters and 1,200 endpoint encounters. [Output](evidence/v0-oracle.txt)

Executed `node tests/routes.js`. Exhausted every legal sequence until success or exhaustion, compared minimum length to the specified par, then permuted each example's physical cards and checked for an ordering that fails. Checked invalid card reuse and the endpoint exchange preceding simultaneous delivery. [Exhaustive counts and examples](evidence/v0-routes.txt)

Chromium displayed a four-panel numerical probe at t=0, .125, .875 and 1. Both hands align at both intermediate frames. Captured at 1240×510, opened for inspection; see the [boundary image](evidence/v0-crossings.png) and [runnable probe](evidence/v0-probe.html). The V0 image is a diagnostic and its bottom padding is tight. The actual game uses a separate responsive view.

## V1 · end-to-end dispatch

Implemented planning, five finite decks, instantaneous ordered cargo exchange, intermediate stamps, exact delivery, incremental playback, pause, editing, best length, replay, route book and per-route draft restoration. Native dialogs and buttons support keyboard and touch. System reduced motion changes the replay to discrete endpoint states. No network request is needed after local loading.

Ran `python tests/browser.py evidence` with real Chromium, a temporary localhost origin, a 1366×900 desktop with reduced motion, and a 390×844 touch context at normal motion. The browser completed all five routes using visible controls. Error and persistence exercise includes failed delivery, reuse disabled, cancellation/undo, reloading the draft, best replay preserving a different draft, malformed JSON, invalid save data and denied storage writes. [Browser output](evidence/v1-browser.txt)

Opened the saved screenshots. On desktop the dial, both current destinations and instruction buttons share one view. Phone stacking keeps the card buttons visible near the bottom of the initial viewport; the Run button and record require scrolling. In the paused image both hands physically moved away from their departure marks. On completion the marker icons clear, both slips receive checks, and the two-card dispatch record accounts for the letter and parcel independently. [Desktop](evidence/v1-desktop.png) · [Delivered](evidence/v1-delivered.png) · [Phone](evidence/v1-mobile.png) · [Paused touch replay](evidence/v1-touch-pause.png)

Independent review is scheduled by the batch lead after freezing V1. No independent score or player study is claimed.

## V2 · account for every handoff

Read the independent V1 arts review for this batch, then reproduced its exact fourth-route BE example in a reduced-motion browser. The frozen V1 record ended with two exchanges and the final positions. [Reproduction text](evidence/v2-before.txt)

Crossing calculations now retain exact integer travel and speed. A shared score enumerates each meeting in temporal order with its simplified fraction of the card duration, clockwise station interval and before/after load assignment. Arrival and service form a separate row, even when the last meeting and a stamp share t=1. Every completed card has a keyboard-accessible disclosure. Both motion modes read the same permanent event sequence.

`node tests/score.js` checks the two carrier reversals, time fractions, cross-seam position, a card with no meeting, empty hands and endpoint ordering. `PYTHONDONTWRITEBYTECODE=1 python tests/event_browser.py evidence` actually dispatched BE and CE on desktop and phone-sized Chromium. In BE the exchanged parcel rides blue from 3/16 to 15/16; CE shows a 00 exchange before blue stamps the letter. Tested closing and reopening the disclosure by keyboard. [Engine result](evidence/v2-score.txt) · [Browser result](evidence/v2-browser.txt) · [Desktop record](evidence/v2-desktop-record.png) · [Phone record](evidence/v2-mobile-record.png)

## V3 · rewind an exchange and try another continuation

The V2 record explains an executed route, but following a reversed handoff and testing an alternative still meant replaying the entire program. Added **Trace & branch**, an isolated trial queue which can open before launch or after a result. It reconstructs the dial, both cargo owners and both target cursors at each event. Previous/Next and the left/right keys can distinguish two successive states at the identical endpoint time. At departure or arrival, pick any card outside the retained prefix to replace the suffix. Restore or dismiss the trial, or explicitly apply it to the editable draft. A trial completion earns no route credit. A previously completed plan with unplayed cards stops the score at the true completion event.

`node tests/workbench.js` checked 3,017 plans (20,995 event frames), checking carrier transitions, stamp progress, endpoints, early completion and source-state immutability. [Model output](evidence/v3-model.txt)

`PYTHONDONTWRITEBYTECODE=1 python tests/workbench_browser.py evidence` operated desktop by keyboard and a 390×844 reduced-motion touch browser. Navigating BE forward and back restored identical rendered hand geometry. Stepping across the two CE events at t=1 changed the next letter target from 00 to 05. In another trial the test replaced the failing AB with BA, restored or canceled tentative changes, adopted BA, reloaded it, and verified that the first credit was awarded by the actual run. [Browser output](evidence/v3-browser.txt)

Opened all four V3 screenshots. The desk places the post dial beside the event text on desktop, and stacks them above the branch point on phones. [Desktop handoff](evidence/v3-desktop-exchange.png) · [Desktop branch](evidence/v3-desktop-branch.png) · [Phone handoff](evidence/v3-mobile-exchange.png) · [Phone branch](evidence/v3-mobile-branch.png)

Reran all V0, V1 and V2 engine and browser checks against the assembled V3 page. The original five-route campaign, storage recovery, keyboard and touch playback, and both V2 review examples passed. [Full regression output](evidence/v3-regression.txt)
