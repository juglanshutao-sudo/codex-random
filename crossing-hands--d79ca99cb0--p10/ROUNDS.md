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
